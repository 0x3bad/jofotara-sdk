"""Native HTTP client. Production is explicit; no automatic retries."""
import base64, json
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import HTTPError
from .validator import validate
ENDPOINT="https://backend.jofotara.gov.jo/core/invoices/"

def parse_submission(status,data):
    if not isinstance(data,dict) or not isinstance(data.get("EINV_STATUS"),str): raise ValueError("Unknown submission outcome")
    qr=data.get("EINV_QR")
    accepted=status==200 and data["EINV_STATUS"] in ("SUBMITTED","ALREADY_SUBMITTED") and isinstance(qr,str) and bool(qr.strip()) and data.get("simulated",False) is False and data.get("official",True) is True and qr.strip() != "SIMULATED-NOT-OFFICIAL"
    return {**data,"httpStatus":status,"accepted":accepted}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
class ProductionClient:
    def __init__(self,client_id,secret_key,*,live=False):
        if live is not True or any(not isinstance(x,str) or not x or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in x) for x in (client_id,secret_key)): raise ValueError("Explicit live authorization and credentials required")
        self._headers={"Client-Id":client_id,"Secret-Key":secret_key,"Content-Type":"application/json"}
    def __repr__(self): return "ProductionClient([REDACTED])"
    def __getstate__(self): raise TypeError("Production clients cannot be serialized")
    def submit_xml(self,xml):
        r=validate(xml)
        if not r.valid: raise ValueError("Local profile validation failed")
        data=xml.encode() if isinstance(xml,str) else xml
        body=json.dumps({"invoice":base64.b64encode(data).decode()}).encode()
        req=Request(ENDPOINT,data=body,headers=self._headers,method="POST")
        opener=build_opener(ProxyHandler({}),NoRedirect())
        try: response=opener.open(req,timeout=30)
        except HTTPError as err: response=err
        with response:
            raw=response.read(16*1024*1024+1)
            if len(raw)>16*1024*1024: raise ValueError("Oversized response; outcome unknown")
            return parse_submission(response.status,json.loads(raw))
