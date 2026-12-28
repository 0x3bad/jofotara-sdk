"""Stateful local-only simulated submission API; no outgoing connections."""
import base64, hashlib, json, threading
from decimal import Decimal, localcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .validator import validate, MAX_BYTES, NS
from .builder import build_invoice
from .errors import explain
from defusedxml import ElementTree as ET

class Simulator:
    """In-memory invoice identity and return tracking; not accounting storage."""
    def __init__(self):
        self.records = {}
        self.uuids = set()
        self.ids = set()
        self.lock = threading.Lock()
    @staticmethod
    def result(status, code=None, issues=None, number=None, uuid=None):
        accepted=status in {"SUBMITTED","ALREADY_SUBMITTED"}
        errors=[] if code is None else [{"EINV_CODE":code,"EINV_MESSAGE":explain(code)["guidance_en"],"guidance_ar":explain(code)["guidance_ar"]}]
        return {"simulated":True,"official":False,"EINV_STATUS":status,
                "EINV_QR":"SIMULATED-NOT-OFFICIAL" if accepted else None,
                "EINV_NUM":number,"EINV_INV_UUID":uuid,
                "EINV_RESULTS":{"status":"PASS" if accepted else "ERROR","ERRORS":errors,"WARNINGS":[]},
                "validation_issues":issues or []}
    def submit(self, xml: bytes):
        r=validate(xml)
        if not r.valid: return 400,self.result("NOT_SUBMITTED","LOCAL_VALIDATION",[x.to_dict() for x in r.issues])
        root=ET.fromstring(xml,forbid_dtd=True,forbid_entities=True,forbid_external=True)
        digest=hashlib.sha256(xml).hexdigest()
        profile=root.find("cbc:InvoiceTypeCode",NS)
        currency=root.findtext("cbc:DocumentCurrencyCode",namespaces=NS)
        seller=(root.findtext("cac:AccountingSupplierParty/cac:Party/cac:PartyTaxScheme/cbc:CompanyID",namespaces=NS),root.findtext("cac:SellerSupplierParty/cac:Party/cac:PartyIdentification/cbc:ID",namespaces=NS))
        with self.lock, localcontext() as ctx:
            ctx.prec=90
            existing=self.records.get(r.identity)
            if existing:
                if existing["digest"]!=digest: return 409,self.result("NOT_SUBMITTED","LOCAL_DUPLICATE_CHANGED")
                return 200,self.result("ALREADY_SUBMITTED",number=existing["number"],uuid=r.identity[1])
            if r.identity[1] in self.uuids or (seller,r.identity[0]) in self.ids: return 409,self.result("NOT_SUBMITTED","LOCAL_DUPLICATE_CHANGED")
            if len(self.records)>=10000: return 503,self.result("NOT_SUBMITTED","LOCAL_CAPACITY")
            total=Decimal(r.totals["total"])
            ref=None
            if profile.text=="381":
                ref_node=root.find("cac:BillingReference/cac:InvoiceDocumentReference",NS)
                ref=(ref_node.findtext("cbc:ID",namespaces=NS),ref_node.findtext("cbc:UUID",namespaces=NS).lower())
                original=self.records.get(ref)
                if not original or original["return"] or original["seller"]!=seller: return 400,self.result("NOT_SUBMITTED","LOCAL_ORIGINAL_NOT_FOUND")
                claimed=Decimal(ref_node.findtext("cbc:DocumentDescription",namespaces=NS))
                if claimed!=original["total"] or profile.get("name")!=original["profile"] or currency!=original["currency"] or total>original["total"]-original["returned"]:
                    return 400,self.result("NOT_SUBMITTED","LOCAL_RETURN_EXCEEDS")
                original["returned"]+=total
            number=f"SIM-{len(self.records)+1:08}"
            self.records[r.identity]={"digest":digest,"number":number,"total":total,"returned":Decimal(0),"return":ref is not None,"profile":profile.get("name"),"currency":currency,"seller":seller}
            self.uuids.add(r.identity[1]); self.ids.add((seller,r.identity[0]))
            return 200,self.result("SUBMITTED",number=number,uuid=r.identity[1])

def make_server(port=8765):
    sim=Simulator()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass  # no payload/credential logging
        def send_json(self,status,obj):
            data=json.dumps(obj,ensure_ascii=False).encode()
            self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(data)
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.send_json(403, {"error":"Local host required","simulated":True})
            if self.path=="/health": self.send_json(200,{"simulated":True,"official":False,"status":"ready"})
            else: self.send_json(404,{"error":"Not found","simulated":True})
        def do_POST(self):
            # Loopback-only server; reject third-party browser origins and non-local Host/DNS rebinding.
            expected=f"127.0.0.1:{self.server.server_port}"
            if self.headers.get_all("Host") != [expected] or self.headers.get_all("Origin",[]) not in ([],["http://"+expected]):
                return self.send_json(403,{"error":"Local origin required","simulated":True})
            if self.headers.get_content_type()!="application/json":
                return self.send_json(415,{"error":"JSON required","simulated":True})
            try:
                lengths=self.headers.get_all("Content-Length",[])
                if len(lengths)!=1 or self.headers.get("Transfer-Encoding") is not None: raise ValueError()
                n=int(lengths[0])
                if n<=0 or n>MAX_BYTES*2: raise ValueError()
                raw=self.rfile.read(n)
                if len(raw)!=n: raise ValueError()
                data=json.loads(raw)
                if not isinstance(data,dict): raise ValueError()
            except (ValueError,UnicodeError,RecursionError,TimeoutError):
                return self.send_json(400,{"error":"Invalid JSON","simulated":True})
            if self.path=="/validate":
                if not isinstance(data.get("xml"),str): return self.send_json(400,{"error":"XML string required"})
                return self.send_json(200,validate(data["xml"]).to_dict())
            if self.path=="/build":
                try: return self.send_json(200,{"xml":build_invoice(data),"simulated":True,"official":False})
                except (ValueError,TypeError,ArithmeticError,UnicodeError,RecursionError): return self.send_json(400,{"error":"Invalid local invoice data","simulated":True})
            if self.path=="/explain":
                return self.send_json(200,explain(str(data.get("code","")),str(data.get("message",""))))
            if self.path!="/core/invoices/": return self.send_json(404,{"error":"Not found","simulated":True})
            if self.headers.get("Client-Id")!="mock-client" or self.headers.get("Secret-Key")!="mock-secret":
                return self.send_json(401,sim.result("NOT_SUBMITTED","LOCAL_AUTH"))
            try: xml=base64.b64decode(data["invoice"],validate=True)
            except (KeyError,ValueError,TypeError): return self.send_json(400,sim.result("NOT_SUBMITTED","LOCAL_VALIDATION"))
            status,result=sim.submit(xml); self.send_json(status,result)
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.daemon_threads=True
    return server
