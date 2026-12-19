"""Local-only HTTP UI and JSON API. No external dependencies."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zeclink import build, inspect, address_info, RequestError

STATIC=Path(__file__).resolve().parent/"static"
FILES={"/":("index.html","text/html; charset=utf-8"),"/styles.css":("styles.css","text/css; charset=utf-8"),
       "/app.js":("app.js","text/javascript; charset=utf-8"),"/vendor/qr.js":("vendor/qr.js","text/javascript; charset=utf-8")}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass  # no URI, payload, or address logging

    def respond(self,status,body,content_type):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def reply(self,status,data):
        self.respond(status,json.dumps(data,ensure_ascii=True).encode(),"application/json; charset=utf-8")

    def do_GET(self):
        if self.path not in FILES:
            return self.reply(404,{"error":"Not found"})
        name, mime=FILES[self.path]
        self.respond(200,(STATIC/name).read_bytes(),mime)

    def do_POST(self):
        # Reject cross-origin browser requests and prevent public binding.
        if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"):
            return self.reply(403,{"error":"Local host required."})
        if self.headers.get("Origin") not in (None,f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"):
            return self.reply(403,{"error":"Cross-origin request rejected."})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=65536 or self.headers.get_content_type()!="application/json":
                raise RequestError("Expected a bounded JSON request.")
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise RequestError("Expected a JSON object.")
            if self.path=="/api/build":
                result=build(data.get("payments"),data.get("network","testnet"),data.get("shielded_only",True))
            elif self.path=="/api/inspect":
                result=inspect(data.get("uri"),data.get("network","auto"),data.get("shielded_only",False))
            elif self.path=="/api/address":
                result=address_info(data.get("address"))
            else:
                return self.reply(404,{"error":"Not found"})
            self.reply(200,result)
        except (RequestError,ValueError,TypeError,OverflowError) as e:
            self.reply(400,{"error":str(e) if isinstance(e,RequestError) else "Malformed request."})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"ZecLink Studio is running: http://127.0.0.1:{server.server_port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
if __name__=="__main__":
    main()
