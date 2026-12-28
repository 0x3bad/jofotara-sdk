"""Security regression tests; no production network calls."""
import http.client, json, pickle, threading, unittest
from jofotara_devkit import ProductionClient, parse_submission, validate
from jofotara_devkit.simulator import make_server
from jofotara_devkit.validator import ROOT, MAX_BYTES

class SecurityTests(unittest.TestCase):
    def test_xml_external_entities_and_encoding(self):
        for x in (b'<!DOCTYPE Invoice [<!ENTITY e SYSTEM "file:///nonexistent">]><Invoice>&e;</Invoice>',
                  b'<!DOCTYPE Invoice SYSTEM "http://127.0.0.1:1/test"><Invoice/>',
                  b'<?xml version="1.0" encoding="UTF-16"?><Invoice/>', b'\x00<Invoice/>', b'\xff'):
            with self.subTest(payload=x): self.assertFalse(validate(x).valid)
    def test_size_depth_and_type(self):
        for x in (b'x'*(MAX_BYTES+1), '<Invoice xmlns="'+ROOT[1:].split('}')[0]+'">'+'<a>'*70+'</a>'*70+'</Invoice>', 123):
            self.assertFalse(validate(x).valid)
    def test_forged_response(self):
        base={"EINV_STATUS":"SUBMITTED","EINV_QR":"mock"}
        for patch in ({"official":False},{"simulated":True},{"simulated":"true"},{"EINV_QR":"SIMULATED-NOT-OFFICIAL"}):
            self.assertFalse(parse_submission(200,{**base,**patch})["accepted"])
    def test_credentials_and_serialization(self):
        for bad in ("", " ", "x\r\nInjected:yes", "x\x00", "x\x7f"):
            with self.assertRaises(ValueError): ProductionClient("id",bad,live=True)
        client=ProductionClient("id","private-test-value",live=True)
        with self.assertRaises(TypeError): pickle.dumps(client)
        self.assertNotIn("private-test-value",repr(client))
    def test_invalid_xml_blocked_before_network(self):
        from unittest.mock import patch
        c=ProductionClient("id","dummy",live=True)
        with patch("jofotara_devkit.client.build_opener") as opener:
            with self.assertRaises(ValueError): c.submit_xml("<!DOCTYPE Invoice><Invoice/>")
            opener.assert_not_called()

class HttpSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,headers,body='{}',path='/validate'):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            conn.request("POST",path,body=body,headers={"Content-Type":"application/json",**headers})
            res=conn.getresponse();res.read();return res.status
        finally:conn.close()
    def test_host_and_origin(self):
        self.assertEqual(403,self.request({"Host":"example.invalid"}))
        self.assertEqual(403,self.request({"Origin":"https://example.invalid"}))
    def test_content_type_and_auth(self):
        self.assertEqual(415,self.request({"Content-Type":"text/plain"}))
        self.assertEqual(401,self.request({},path="/core/invoices/"))
    def test_content_length_and_transfer_encoding(self):
        self.assertEqual(400,self.request({"Content-Length":str(MAX_BYTES*2+1)}))
        self.assertEqual(400,self.request({"Transfer-Encoding":"chunked","Content-Length":"2"}))
    def test_bad_json_and_non_object(self):
        for body in ('{','[]','null'):
            self.assertEqual(400,self.request({},body))
