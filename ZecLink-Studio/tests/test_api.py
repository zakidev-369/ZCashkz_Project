import json
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from app import Handler
from zeclink import TEST_SAPLING

class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def post(self,path,payload,origin=None):
        headers={"Content-Type":"application/json"}
        if origin:headers["Origin"]=origin
        req=Request(self.url+path,data=json.dumps(payload).encode(),headers=headers)
        with urlopen(req,timeout=5) as r:return json.load(r)
    def test_ui_and_assets(self):
        for path in ("/","/app.js","/styles.css","/vendor/qr.js"):
            with urlopen(self.url+path,timeout=5) as r:
                self.assertEqual(r.status,200)
                self.assertEqual(r.headers["Cache-Control"],"no-store")
                self.assertGreater(len(r.read()),500)
    def test_create_inspect(self):
        result=self.post("/api/build",{"payments":[{"address":TEST_SAPLING,"amount":"0.025","memo":"REF"}]})
        self.assertEqual(result,self.post("/api/inspect",{"uri":result["uri"]}))
    def test_bad_amount(self):
        with self.assertRaises(HTTPError) as ctx:
            self.post("/api/build",{"payments":[{"address":TEST_SAPLING,"amount":"0.000000001"}]})
        self.assertEqual(ctx.exception.code,400)
    def test_cross_origin(self):
        with self.assertRaises(HTTPError) as ctx:
            self.post("/api/inspect",{"uri":"zcash:"+TEST_SAPLING},"https://evil.example")
        self.assertEqual(ctx.exception.code,403)
    def test_address_endpoint(self):
        self.assertEqual(self.post("/api/address",{"address":TEST_SAPLING})["network"],"testnet")
    def test_unknown_path(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.url+"/../zeclink.py",timeout=5)
        self.assertEqual(ctx.exception.code,404)
