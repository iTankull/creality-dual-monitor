import json
import threading
import time
from datetime import datetime, timezone

from websocket import WebSocketApp

PRINTERS = {
    "ke": {"name": "Ender 3 V3 KE", "ip": "192.168.15.4"},
    "k1c": {"name": "Creality K1C", "ip": "192.168.15.6"},
}

def first(data, *keys):
    for key in keys:
        value = data.get(key)
        if value is not None:
            return value
    return None

def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def normalize(key, raw, connected, last_seen):
    data = dict(raw)
    state_value = number(first(data, "state", "printStatus"))
    device_state = number(first(data, "deviceState"))
    labels = {
        0: "Ociosa", 1: "Imprimindo", 2: "Concluída",
        3: "Falha", 4: "Cancelada", 5: "Pausada",
        6: "Pausada", 7: "Ocupada", 8: "Imprimindo",
    }
    status = labels.get(int(state_value), "Conectada" if connected else "Offline") if state_value is not None else ("Conectada" if connected else "Offline")
    if device_state == -1:
        connected = False
        status = "Offline"
    structured = data.get("temperature") if isinstance(data.get("temperature"), dict) else {}
    nozzle = structured.get("nozzle", {}) if isinstance(structured.get("nozzle"), dict) else {}
    bed = structured.get("bed", {}) if isinstance(structured.get("bed"), dict) else {}
    progress = number(first(data, "printProgress", "dProgress"))
    if progress is not None:
        progress = max(0, min(100, progress))
    remaining = number(first(data, "printLeftTime", "printTimeLeft"))
    elapsed = number(first(data, "printJobTime", "printTime"))
    return {
        "id": key,
        "name": PRINTERS[key]["name"],
        "ip": PRINTERS[key]["ip"],
        "connected": bool(connected),
        "status": status if connected else "Offline",
        "state_code": state_value,
        "file": first(data, "printFileName", "printName", "fileName"),
        "nozzle": {
            "current": number(first(data, "nozzleTemp", "nozzleTemperature")) if not nozzle else number(first(nozzle, "value", "temperature")),
            "target": number(first(data, "nozzleTemp2", "targetNozzleTemp", "nozzleTarget")) if not nozzle else number(nozzle.get("target")),
        },
        "bed": {
            "current": number(first(data, "bedTemp", "bedTemp0", "bedTemperature")) if not bed else number(first(bed, "value", "temperature")),
            "target": number(first(data, "bedTemp2", "targetBedTemp", "targetBedTemp0", "bedTarget")) if not bed else number(bed.get("target")),
        },
        "progress": progress,
        "remaining_seconds": remaining,
        "elapsed_seconds": elapsed,
        "last_seen": last_seen,
        "error": data.get("err"),
    }

class PrinterMonitor:
    def __init__(self, key, on_event=None):
        self.key = key
        self.ip = PRINTERS[key]["ip"]
        self.on_event = on_event
        self.lock = threading.Lock()
        self.raw = {}
        self.connected = False
        self.last_seen = None
        self.last_event_state = None
        self.was_connected = False
        self.ws = None
        self.thread = threading.Thread(target=self._run, daemon=True, name=f"CrealityWS-{key}")
        self.thread.start()

    def _emit(self, event, detail=""):
        if self.on_event:
            self.on_event({"printer": self.key, "event": event, "detail": detail})

    def _on_open(self, ws):
        with self.lock:
            self.connected = True
            self.last_seen = datetime.now(timezone.utc).isoformat()
        self.was_connected = True
        self._emit("connected")
        def poll():
            while self.ws is ws and ws.keep_running:
                try:
                    ws.send(json.dumps({"method": "get", "params": {"printStatus": 1}}))
                except Exception:
                    break
                time.sleep(5)
        threading.Thread(target=poll, daemon=True, name=f"CrealityPoll-{self.key}").start()

    def _on_message(self, ws, message):
        if message == "ok":
            return
        try:
            payload = json.loads(message)
        except (TypeError, ValueError):
            return
        if not isinstance(payload, dict):
            return
        if payload.get("ModeCode") == "heart_beat":
            try:
                ws.send("ok")
            except Exception:
                pass
            return
        with self.lock:
            self.raw.update(payload)
            self.last_seen = datetime.now(timezone.utc).isoformat()
            self.connected = True
            snapshot = dict(self.raw)
        state = number(first(snapshot, "state", "printStatus"))
        device_state = number(first(snapshot, "deviceState"))
        current = "offline" if device_state == -1 else state
        previous = self.last_event_state
        if current in (2, 3, 4) and previous in (1, 5, 6, 8):
            self._emit({2: "completed", 3: "failed", 4: "cancelled"}[current], first(snapshot, "printFileName", "printName") or "")
        self.last_event_state = current

    def _on_error(self, ws, error):
        self._emit("error", str(error)[:180])

    def _on_close(self, ws, code, reason):
        with self.lock:
            self.connected = False
        if self.was_connected:
            self._emit("disconnected")
            self.was_connected = False

    def _run(self):
        delay = 1
        while True:
            try:
                self.ws = WebSocketApp(
                    f"ws://{self.ip}:9999",
                    on_open=self._on_open,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                )
                self.ws.run_forever(ping_interval=25, ping_timeout=10, reconnect=0)
            except Exception as exc:
                self._emit("error", str(exc)[:180])
            with self.lock:
                self.connected = False
            time.sleep(delay)
            delay = min(delay * 2, 15)

    def snapshot(self):
        with self.lock:
            return normalize(self.key, self.raw, self.connected, self.last_seen)

class MonitorHub:
    def __init__(self, on_event=None):
        self.monitors = {key: PrinterMonitor(key, on_event) for key in PRINTERS}

    def snapshot(self):
        return {key: monitor.snapshot() for key, monitor in self.monitors.items()}

