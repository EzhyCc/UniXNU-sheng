from http.server import HTTPServer,BaseHTTPRequestHandler
import hashlib, pathlib,time
class Receive(BaseHTTPRequestHandler):
 def do_PUT(self):
  n=int(self.headers.get("Content-Length",0))
  if self.path!="/p0-02" or not 130000000<n<155000000: return self.send_error(400)
  self.connection.settimeout(45)
  b=self.rfile.read(n)
  h=hashlib.sha256(b).hexdigest()
  if len(b)!=n or b[:4].hex()!="cffaedfe" or h.startswith("4ed9c503"): return self.send_error(422,h)
  with open("work/p0-02-vm.macho","xb") as f: f.write(b)
  self.send_response(201)
  self.end_headers()
  self.wfile.write((h+"\n").encode())
  self.server.done=True
s=HTTPServer(("127.0.0.1",18133),Receive)
s.timeout=10
end=time.time()+3600
while not getattr(s,"done",False) and time.time()<end: s.handle_request()
