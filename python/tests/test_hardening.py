import copy
import concurrent.futures
import unittest
import xml.etree.ElementTree as ET
from test_devkit import invoice
from jofotara_devkit import build_invoice, validate
from jofotara_devkit.validator import NS
from jofotara_devkit.simulator import Simulator

class HardeningTests(unittest.TestCase):
    def test_duplicate_parent(self):
        r=ET.fromstring(build_invoice(invoice()))
        ET.SubElement(r,"{"+NS["cac"]+"}AccountingSupplierParty")
        self.assertFalse(validate(ET.tostring(r)).valid)
    def test_mixed_scalar(self):
        r=ET.fromstring(build_invoice(invoice()))
        ET.SubElement(r.find("cbc:ID",NS),"{"+NS["cbc"]+"}ID").text="shadow"
        self.assertFalse(validate(ET.tostring(r)).valid)
    def test_charge_indicator(self):
        r=ET.fromstring(build_invoice(invoice()))
        r.find("cac:AllowanceCharge/cbc:ChargeIndicator",NS).text="true"
        self.assertFalse(validate(ET.tostring(r)).valid)
    def test_uuid_reuse_and_seller_id_reuse(self):
        sim=Simulator();orig=invoice();self.assertEqual(200,sim.submit(build_invoice(orig).encode())[0])
        changed=copy.deepcopy(orig);changed["id"]="another"
        self.assertEqual(409,sim.submit(build_invoice(changed).encode())[0])
        changed=copy.deepcopy(orig);changed["uuid"]="99999999-9999-4999-8999-999999999999"
        self.assertEqual(409,sim.submit(build_invoice(changed).encode())[0])
    def test_cross_seller_return(self):
        sim=Simulator();self.assertEqual(200,sim.submit(build_invoice(invoice()).encode())[0])
        d=invoice(returns=True);d["seller"]["taxId"]="11111111";d["returnReference"]["originalTotal"]="22.04"
        self.assertEqual(400,sim.submit(build_invoice(d).encode())[0])
    def test_concurrent_duplicates(self):
        sim=Simulator();doc=build_invoice(invoice()).encode()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            outcomes=list(pool.map(sim.submit,[doc]*32))
        self.assertTrue(all(status==200 for status,_ in outcomes))
        self.assertEqual(1,sum(r["EINV_STATUS"]=="SUBMITTED" for _,r in outcomes))
    def test_invalid_profile_types(self):
        for value in ([],{},0,True):
            d=invoice();d["profile"]=value
            with self.assertRaises(ValueError):build_invoice(d)
