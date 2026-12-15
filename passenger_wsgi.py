"""Adaptador WSGI/Passenger para hospedagem cPanel (ex.: Hostmach).
No cPanel: Setup Python App -> arquivo de inicialização passenger_wsgi.py,
ponto de entrada application. O mesmo app.py roda sozinho em VPS/Render."""
import io
from app import H as Handler

class _Bridge(Handler):
    def __init__(self, environ):
        self.path = environ.get("PATH_INFO", "/")
        if environ.get("QUERY_STRING"):
            self.path += "?" + environ["QUERY_STRING"]
        self.command = environ.get("REQUEST_METHOD", "GET")
        length = int(environ.get("CONTENT_LENGTH") or 0)
        self.rfile = io.BytesIO(environ["wsgi.input"].read(length) if length else b"")
        self.wfile = io.BytesIO()
        self.headers = {
            "Content-Type": environ.get("CONTENT_TYPE", ""),
            "Content-Length": str(length),
        }
        self._status = 200
        self._headers = []

    def send_response(self, code, message=None):
        self._status = code

    def send_header(self, key, value):
        self._headers.append((key, value))

    def end_headers(self):
        pass

    def log_message(self, *args):
        pass

def application(environ, start_response):
    bridge = _Bridge(environ)
    if bridge.command == "POST":
        bridge.do_POST()
    else:
        bridge.do_GET()
    body = bridge.wfile.getvalue()
    headers = bridge._headers or [("Content-Type", "text/html; charset=utf-8")]
    start_response(f"{bridge._status} OK", headers)
    return [body]
