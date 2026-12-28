import base64
import copy
import json
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
import xml.etree.ElementTree as ET
from jofotara_devkit.builder import build_invoice
from jofotara_devkit.validator import validate, NS
from jofotara_devkit.simulator import Simulator, make_server
from jofotara_devkit.errors import explain

SAMPLE = json.loads((Path(__file__).resolve().parents[2]/"examples/devkit/invoice.json").read_text())
def invoice(profile="012", returns=False):
    d=copy.deepcopy(SAMPLE); d["profile"]=profile
    if profile.endswith("1"): d["lines"][0].update(rate="0",category="O")
    if profile.endswith("3"): d["lines"][0]["specialTax"]="3"
    if profile[1]=="2": d["buyer"]={"name":"مشتري تجريبي"}
    if returns:
        d.pop("buyer",None)
        d["id"]="RETURN-1"; d["uuid"]="22222222-2222-4222-8222-222222222222"; d["counter"]=2
        d["returnReference"]={"id":SAMPLE["id"],"uuid":SAMPLE["uuid"],"originalTotal":"100","reason":"Test return"}
    return d

class ValidatorTests(unittest.TestCase):
    def test_general(self):
        result=validate(build_invoice(invoice()))
        self.assertTrue(result.valid); self.assertEqual(result.totals["total"],"22.040000000")
    def test_all_six_types(self):
        for profile in ("011","021","012","022","013","023"):
            for returns in (False,True):
                with self.subTest(profile=profile,returns=returns):
                    self.assertTrue(validate(build_invoice(invoice(profile,returns))).valid)
    def test_expanded_profiles(self):
        from jofotara_devkit.validator import PROFILES,CURRENCIES
        for profile in sorted(PROFILES):
            for currency in sorted(CURRENCIES):
                d=invoice();d["profile"]=profile;d["currency"]=currency;d["buyer"]={"name":"Buyer","id":"00000000","idScheme":"TN"}
                d["lines"][0].update(rate="0",category="O")
                self.assertTrue(validate(build_invoice(d)).valid,(profile,currency))
    def test_consumer_price(self):
        d=invoice();d["lines"][0]["consumerPrice"]="12"
        self.assertEqual(validate(build_invoice(d)).totals["total"],"22.840000000")
    def test_foreign_buyer(self):
        d=invoice();d["currency"]="USD"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_special_totals(self):
        r=validate(build_invoice(invoice("013")))
        self.assertEqual(r.totals["tax"],"3.520000000"); self.assertEqual(r.totals["total"],"25.520000000")
    def test_income(self):
        self.assertEqual(validate(build_invoice(invoice("011"))).totals["tax"],"0.000000000")
    def test_wrong_totals(self):
        xml=build_invoice(invoice()).replace(">22.040000000</cbc:PayableAmount>",">23.040000000</cbc:PayableAmount>")
        self.assertIn("TOTAL",[x.code for x in validate(xml).issues])
    def test_strict_arithmetic(self):
        xml=build_invoice(invoice()).replace(">22.040000000</cbc:PayableAmount>",">22.041000000</cbc:PayableAmount>")
        self.assertFalse(validate(xml).valid)
    def test_dtd(self):
        self.assertEqual(validate('<!DOCTYPE Invoice [<!ENTITY x SYSTEM "file:///etc/passwd">]><Invoice>&x;</Invoice>').issues[0].code,"XML_UNSAFE")
    def test_unsafe_utf16(self):
        self.assertEqual(validate("<xml/>".encode("utf-16")).issues[0].code,"XML_UNSAFE")
    def test_oversized(self):
        self.assertEqual(validate("x"*2097153).issues[0].code,"XML_UNSAFE")
    def test_bad_xml(self):
        self.assertEqual(validate("<x").issues[0].code,"XML_INVALID")
    def test_wrong_root(self):
        self.assertEqual(validate("<Invoice/>").issues[0].code,"ROOT")
    def test_invalid_date(self):
        d=invoice();d["issueDate"]="2026-02-30"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_invalid_uuid(self):
        d=invoice();d["uuid"]="bad"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_duplicate_line_id(self):
        d=invoice();d["lines"].append(d["lines"][0])
        root=ET.fromstring(build_invoice(d));lines=root.findall("cac:InvoiceLine",NS); lines[1].find("cbc:ID",NS).text="1"
        self.assertIn("LINES",[x.code for x in validate(ET.tostring(root)).issues])
    def test_duplicate_header(self):
        root=ET.fromstring(build_invoice(invoice()));root.append(copy.deepcopy(root.find("cbc:ID",NS)))
        self.assertIn("REQUIRED",[x.code for x in validate(ET.tostring(root)).issues])
    def test_currency(self):
        self.assertIn("CURRENCY",[x.code for x in validate(build_invoice(invoice()).replace('currencyID="JO"','currencyID="JOD"')).issues])
    def test_buyer_required(self):
        d=invoice("022");d.pop("buyer")
        with self.assertRaises(ValueError):build_invoice(d)
    def test_buyer_threshold(self):
        d=invoice("011");d["lines"][0].update(unitPrice="6000")
        with self.assertRaises(ValueError):build_invoice(d)
    def test_decimal_string(self):
        d=invoice();d["lines"][0]["unitPrice"]=0.1
        with self.assertRaises(ValueError):build_invoice(d)
    def test_exponent(self):
        d=invoice();d["lines"][0]["unitPrice"]="1e1"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_tax_category(self):
        d=invoice();d["lines"][0]["category"]="O"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_zero_category(self):
        d=invoice();d["lines"][0].update(category="Z",rate="0")
        self.assertTrue(validate(build_invoice(d)).valid)
    def test_injection_escape(self):
        d=invoice();d["lines"][0]["name"]="& <قهوة>"
        root=ET.fromstring(build_invoice(d))
        self.assertEqual(root.findtext("cac:InvoiceLine/cac:Item/cbc:Name",namespaces=NS),"& <قهوة>")
    def test_invalid_discount(self):
        d=invoice();d["lines"][0]["discount"]="100"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_invalid_qty(self):
        d=invoice();d["lines"][0]["quantity"]="0"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_special_tax_only_special(self):
        d=invoice();d["lines"][0]["specialTax"]="1"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_return_reference(self):
        d=invoice(returns=True);d["returnReference"]["originalTotal"]="1"
        with self.assertRaises(ValueError):build_invoice(d)
    def test_explain_bilingual(self):
        r=explain("unknown","Bayer name is missing")
        self.assertIn("المشتري",r["guidance_ar"]);self.assertFalse(r["official"])

class SimulatorTests(unittest.TestCase):
    def setUp(self):self.sim=Simulator();self.xml=build_invoice(invoice()).encode()
    def test_submission(self):
        status,r=self.sim.submit(self.xml)
        self.assertEqual(status,200);self.assertTrue(r["simulated"]);self.assertFalse(r["official"]);self.assertEqual(r["EINV_STATUS"],"SUBMITTED");self.assertEqual(r["EINV_QR"],"SIMULATED-NOT-OFFICIAL")
    def test_duplicate(self):
        self.sim.submit(self.xml);status,r=self.sim.submit(self.xml)
        self.assertEqual((status,r["EINV_STATUS"]),(200,"ALREADY_SUBMITTED"))
    def test_changed_duplicate(self):
        self.sim.submit(self.xml);d=invoice();d["note"]="changed"
        self.assertEqual(self.sim.submit(build_invoice(d).encode())[0],409)
    def test_invalid_payload(self):self.assertEqual(self.sim.submit(b"<bad/>")[0],400)
    def test_return_missing(self):
        self.assertEqual(self.sim.submit(build_invoice(invoice(returns=True)).encode())[0],400)
    def test_cumulative_return(self):
        self.sim.submit(self.xml); d=invoice(returns=True); d["returnReference"]["originalTotal"]="22.040"
        self.assertEqual(self.sim.submit(build_invoice(d).encode())[0],200)
        d["id"]="RETURN-2";d["uuid"]="33333333-3333-4333-8333-333333333333"
        self.assertEqual(self.sim.submit(build_invoice(d).encode())[0],400)

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0);cls.origin=f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def post(self,path,body,headers=None):
        req=urllib.request.Request(self.origin+path,data=json.dumps(body).encode(),headers={"Content-Type":"application/json",**(headers or {})})
        try:
            with urllib.request.urlopen(req,timeout=3) as resp:return resp.status,json.load(resp)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def test_health(self):
        with urllib.request.urlopen(self.origin+"/health",timeout=3) as r:self.assertFalse(json.load(r)["official"])
    def test_build_validate_submit(self):
        s,r=self.post("/build",invoice());self.assertEqual(s,200)
        xml=r["xml"];self.assertTrue(self.post("/validate",{"xml":xml})[1]["valid"])
        payload={"invoice":base64.b64encode(xml.encode()).decode()}
        headers={"Client-Id":"mock-client","Secret-Key":"mock-secret"}
        self.assertEqual(self.post("/core/invoices/",payload,headers)[1]["EINV_STATUS"],"SUBMITTED")
        self.assertEqual(self.post("/core/invoices/",payload,headers)[1]["EINV_STATUS"],"ALREADY_SUBMITTED")
    def test_reject_real_credentials(self):
        self.assertEqual(self.post("/core/invoices/",{"invoice":"eA=="},{"Client-Id":"not-a-mock","Secret-Key":"not-a-mock"})[0],401)
    def test_bad_base64(self):
        self.assertEqual(self.post("/core/invoices/",{"invoice":"!"},{"Client-Id":"mock-client","Secret-Key":"mock-secret"})[0],400)
    def test_cross_origin(self):
        self.assertEqual(self.post("/validate",{"xml":"x"},{"Origin":"https://example.org"})[0],403)
    def test_bad_host(self):
        self.assertEqual(self.post("/validate",{"xml":"x"},{"Host":"example.org"})[0],403)

if __name__=="__main__":unittest.main()
