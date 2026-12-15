import os, threading, time, webbrowser, urllib.request, sys
from pathlib import Path
import pystray
from PIL import Image, ImageDraw
from server import create_server

APP_VERSION = os.environ.get("CDM_VERSION", "6.0.0").lstrip("v")
URL = "http://127.0.0.1:8765/"
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
UPDATER = APP_DIR / "CrealityDualMonitorUpdater.exe"
server = None

def make_icon():
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((4, 4, 60, 60), radius=14, fill=(42, 92, 210, 255))
    d.rounded_rectangle((12, 14, 52, 44), radius=4, outline="white", width=3)
    d.line((20, 51, 44, 51), fill="white", width=3)
    d.line((32, 44, 32, 51), fill="white", width=3)
    d.ellipse((21, 24, 27, 30), fill=(80, 230, 170, 255))
    d.ellipse((37, 24, 43, 30), fill=(80, 230, 170, 255))
    return image

def start_server():
    global server
    try:
        server = create_server()
    except OSError:
        return
    threading.Thread(target=server.serve_forever, name="CrealityHTTP", daemon=True).start()

def open_dashboard(icon, item):
    for _ in range(20):
        try:
            with urllib.request.urlopen(URL + "health", timeout=0.5):
                break
        except Exception:
            time.sleep(0.25)
    webbrowser.open(URL)

def check_updates(icon, item):
    if not UPDATER.exists():
        icon.notify("O atualizador não foi encontrado. Reinstale a versão 6.", "Creality Dual Monitor")
        return
    try:
        import subprocess
        subprocess.Popen([str(UPDATER), "--check", "--current-version", APP_VERSION], cwd=str(APP_DIR), close_fds=True)
    except Exception as exc:
        icon.notify(f"Não foi possível iniciar o atualizador: {exc}", "Creality Dual Monitor")

def quit_app(icon, item):
    icon.stop()
    if server:
        server.shutdown()
        server.server_close()

def main():
    start_server()
    icon = pystray.Icon("CrealityDualMonitor", make_icon(), f"Creality Dual Monitor v{APP_VERSION}",
        menu=pystray.Menu(
            pystray.MenuItem("Abrir painel", open_dashboard, default=True),
            pystray.MenuItem("Verificar atualizações", check_updates),
            pystray.MenuItem("Sair", quit_app),
        ))
    icon.run()

if __name__ == "__main__":
    main()
