from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from pathlib import Path
import json, subprocess, sys
from version import VERSION as APP_VERSION

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
APP_EXE = Path(sys.executable).resolve()
UPDATER = APP_EXE.with_name("CrealityDualMonitorUpdater.exe") if getattr(sys, "frozen", False) else Path(__file__).resolve().parent / "dist" / "CrealityDualMonitorUpdater.exe"
PRINTERS = {
    "ke": "http://192.168.15.4:8080/?action=stream",
    "k1c": "http://192.168.15.6:8080/?action=stream",
}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, monitor_hub=None, **kwargs):
        self.monitor_hub = monitor_hub
        super().__init__(*args, directory=str(BASE), **kwargs)

    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/check-updates":
            if not UPDATER.is_file():
                self._json(503, {"ok": False, "message": "Atualizador não encontrado. Reinstale a versão atual."})
                return
            try:
                subprocess.Popen([str(UPDATER), "--check", "--current-version", APP_VERSION], cwd=str(UPDATER.parent), close_fds=True)
                self._json(202, {"ok": True, "message": "Verificação iniciada. Confira a janela do atualizador."})
            except Exception as exc:
                self._json(500, {"ok": False, "message": str(exc)})
            return
        self.send_error(404)

    def do_GET(self):
        if self.path == "/api/version":
            self._json(200, {"version": APP_VERSION})
            return
        if self.path == "/api/status":
            if not self.monitor_hub:
                self._json(503, {"ok": False, "message": "Monitor de impressoras não iniciado."})
                return
            self._json(200, {"printers": self.monitor_hub.snapshot()})
            return
        if self.path.startswith("/stream/"):
            key = self.path.split("/stream/", 1)[1].split("?", 1)[0]
            upstream = PRINTERS.get(key)
            if not upstream:
                self.send_error(404, "Câmera desconhecida")
                return
            try:
                req = Request(upstream, headers={
                    "User-Agent": "Mozilla/5.0 CrealityDualMonitor/1.0",
                    "Accept": "multipart/x-mixed-replace,image/*,*/*;q=0.8",
                    "Connection": "keep-alive",
                })
                response = urlopen(req, timeout=12)
                self.send_response(200)
                self.send_header("Content-Type", response.headers.get("Content-Type", "multipart/x-mixed-replace"))
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.send_header("Pragma", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    while True:
                        chunk = response.read1(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    response.close()
            except HTTPError as exc:
                self.send_error(exc.code, f"A impressora respondeu HTTP {exc.code}")
            except (URLError, TimeoutError, OSError) as exc:
                self.send_error(502, f"Não foi possível acessar {key}: {exc}")
            return
        if self.path == "/health":
            body = b"Creality Dual Monitor proxy OK"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, fmt, *args):
        pass

def create_server(monitor_hub=None):
    def handler(*args, **kwargs):
        Handler(*args, monitor_hub=monitor_hub, **kwargs)
    return ThreadingHTTPServer(("127.0.0.1", 8765), handler)
