import threading, time, webbrowser, urllib.request, sys, queue
from pathlib import Path
import pystray
from PIL import Image, ImageDraw
from server import create_server
from telemetry import MonitorHub
from version import VERSION as APP_VERSION

URL = "http://127.0.0.1:8765/"
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
UPDATER = APP_DIR / "CrealityDualMonitorUpdater.exe"
server = None
events = queue.Queue()
hub = None
tray_icon = None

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

def notify_windows(title, message):
    try:
        from winotify import Notification, audio
        toast = Notification(app_id="Creality Dual Monitor", title=title, msg=message)
        toast.set_audio(audio.Default, loop=False)
        toast.show()
    except Exception:
        if tray_icon:
            try:
                tray_icon.notify(message, title)
            except Exception:
                pass

def notification_worker():
    labels = {
        "completed": ("Impressão concluída", "A impressão terminou."),
        "failed": ("Falha na impressão", "A impressora reportou uma falha."),
        "cancelled": ("Impressão cancelada", "A impressão foi cancelada."),
        "disconnected": ("Impressora desconectada", "A conexão com a impressora foi perdida."),
    }
    while True:
        event = events.get()
        kind = event.get("event")
        if kind in labels:
            title, message = labels[kind]
            printer = "Ender 3 V3 KE" if event["printer"] == "ke" else "Creality K1C"
            detail = f" ({event['detail']})" if event.get("detail") else ""
            notify_windows(title, f"{printer}: {message}{detail}")

def start_server():
    global server, hub
    hub = MonitorHub(on_event=events.put)
    server = create_server(hub)
    threading.Thread(target=server.serve_forever, name="CrealityHTTP", daemon=True).start()
    threading.Thread(target=notification_worker, name="CrealityNotifications", daemon=True).start()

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
        icon.notify("O atualizador não foi encontrado. Reinstale a versão 7.", "Creality Dual Monitor")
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
    global tray_icon
    start_server()
    tray_icon = pystray.Icon("CrealityDualMonitor", make_icon(), f"Creality Dual Monitor v{APP_VERSION}",
        menu=pystray.Menu(
            pystray.MenuItem("Abrir painel", open_dashboard, default=True),
            pystray.MenuItem("Verificar atualizações", check_updates),
            pystray.MenuItem("Sair", quit_app),
        ))
    tray_icon.run()

if __name__ == "__main__":
    main()
