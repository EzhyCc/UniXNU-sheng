from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socketserver import TCPServer
root=Path(__file__).resolve().parent/'vm-results'
root.mkdir(exist_ok=True)
class Handler(BaseHTTPRequestHandler):
    def do_PUT(self):
        name=self.path.strip('/')
        if name not in {'kb.log','wifi.log','status.txt','kernel.macho','board.toml','build-script.py'}:
            self.send_error(403); return
        size=int(self.headers.get('Content-Length','0'))
        with (root/name).open('wb') as f:
            while size:
                block=self.rfile.read(min(size,1048576))
                if not block: break
                f.write(block); size-=len(block)
        self.send_response(200); self.end_headers()
class Server(HTTPServer):
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name='localhost'
        self.server_port=self.server_address[1]
Server(('0.0.0.0',8102),Handler).serve_forever()
