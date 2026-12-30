"""Server lokal SignBridge (stdlib). Jalankan: python3 server.py -> http://localhost:8765
POST /transcribe meneruskan klip ke adapter fail-closed; key tidak pernah dicetak."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from adapter import AdapterNotConfigured, transcribe_clip

HERE = Path(__file__).parent


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = (HERE / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/transcribe":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length") or 0)
        clip = self.rfile.read(n) if n else b""
        mime = (self.headers.get("Content-Type") or "video/webm").split(";")[0].strip()
        try:
            out, code = transcribe_clip(clip, mime_type=mime or "video/webm"), 200
        except (AdapterNotConfigured, ValueError, RuntimeError) as e:
            out, code = {"error": str(e)}, 501
        body = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("SignBridge di http://localhost:8765 (adapter fail-closed sampai portal aktif)")
    HTTPServer(("127.0.0.1", 8765), H).serve_forever()
