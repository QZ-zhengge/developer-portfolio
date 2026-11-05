"""
System Monitor Backend - Real-time CPU / Memory / Disk stats via Flask
Serves the frontend from ../frontend/
"""
import json
import os
import platform
import threading
import time
import urllib.request

import psutil
from flask import Flask, Response, send_from_directory

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
LHM_URL = "http://localhost:8085/data.json"

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

# ── CPU percent cache (thread-safe, avoids rapid-fire reads) ─────────────────
_cpu_lock = threading.Lock()
_cpu_cache = {"per_core": [], "total": 0.0, "ts": 0.0}
_CPU_MIN_INTERVAL = 0.5  # seconds between reads

# ── Temperature helpers ──────────────────────────────────────────────────────

# Sensors to skip (not useful for display)
_SKIP_KEYWORDS = {"Distance to TjMax", "Resolution", "Limit", "Warning", "Critical"}


def get_temperatures_lhm():
    """Read temperatures from LibreHardwareMonitor HTTP API."""
    temps = {}
    try:
        raw = urllib.request.urlopen(LHM_URL, timeout=2).read()
        data = json.loads(raw)
        _walk_lhm(data, temps)
    except Exception:
        pass
    return temps


def _walk_lhm(node, out, hw_label=""):
    """Recursively walk LHM JSON tree, collect temperature sensors."""
    name = node.get("Text", "")
    node_type = node.get("Type", "")
    image = node.get("ImageURL", "")

    # Category nodes (Voltages, Temperatures, etc.) - skip updating hw_label
    _CATEGORIES = {"Voltages", "Powers", "Clocks", "Temperatures", "Loads", "Data", "Timings", "Control"}

    # Update hardware label at actual hardware nodes (have icon, no Type, not a category)
    if image and image.endswith(".png") and not node_type and name not in _CATEGORIES:
        hw_label = name

    if node_type == "Temperature":
        value_str = node.get("Value", "")
        try:
            # Handle both "60.0 C" and "60.0 °C"
            value = float(value_str.replace("°C", "").replace("C", "").strip())
        except (ValueError, AttributeError):
            return
        # Skip noisy sensors
        if any(skip in name for skip in _SKIP_KEYWORDS):
            return
        # Build display name
        key = f"{hw_label} / {name}" if hw_label and hw_label != name else name
        out[key] = value

    for child in node.get("Children", []):
        _walk_lhm(child, out, hw_label)


def get_temperatures():
    temps = get_temperatures_lhm()
    return temps if temps else {"N/A": None}


# ── Stats collector ──────────────────────────────────────────────────────────

def _get_cpu_percent():
    """Thread-safe CPU percent with caching to avoid rapid-fire 0/100 readings."""
    now = time.time()
    with _cpu_lock:
        # Reuse cache if called too frequently
        if now - _cpu_cache["ts"] < _CPU_MIN_INTERVAL and _cpu_cache["per_core"]:
            return _cpu_cache["total"], _cpu_cache["per_core"]
        # Read once with percpu=True, derive total from average
        per_core = psutil.cpu_percent(interval=0.1, percpu=True)
        total = round(sum(per_core) / len(per_core), 1) if per_core else 0.0
        _cpu_cache["per_core"] = per_core
        _cpu_cache["total"] = total
        _cpu_cache["ts"] = now
        return total, per_core


def collect_stats():
    # CPU — single read, thread-safe
    cpu_pct, cpu_per_core = _get_cpu_percent()
    freq = psutil.cpu_freq()
    cpu_freq_mhz = round(freq.current, 0) if freq else None

    # Memory
    vm = psutil.virtual_memory()
    swap = psutil.swap_memory()

    # Disks
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total_gb": round(usage.total / 1e9, 1),
                "used_gb": round(usage.used / 1e9, 1),
                "free_gb": round(usage.free / 1e9, 1),
                "percent": usage.percent,
            })
        except PermissionError:
            pass

    # Network
    net = psutil.net_io_counters()

    # Temperatures
    temps = get_temperatures()

    # Uptime
    boot_ts = psutil.boot_time()
    uptime_s = int(time.time() - boot_ts)
    h, rem = divmod(uptime_s, 3600)
    m, s = divmod(rem, 60)
    uptime_str = f"{h}h {m}m {s}s"

    return {
        "cpu": {
            "percent": cpu_pct,
            "per_core": cpu_per_core,
            "freq_mhz": cpu_freq_mhz,
            "cores_logical": psutil.cpu_count(logical=True),
            "cores_physical": psutil.cpu_count(logical=False),
        },
        "memory": {
            "total_gb": round(vm.total / 1e9, 2),
            "used_gb": round(vm.used / 1e9, 2),
            "available_gb": round(vm.available / 1e9, 2),
            "percent": vm.percent,
            "swap_total_gb": round(swap.total / 1e9, 2),
            "swap_used_gb": round(swap.used / 1e9, 2),
            "swap_percent": swap.percent,
        },
        "disks": disks,
        "network": {
            "bytes_sent_mb": round(net.bytes_sent / 1e6, 2),
            "bytes_recv_mb": round(net.bytes_recv / 1e6, 2),
        },
        "temperatures": temps,
        "uptime": uptime_str,
        "timestamp": time.strftime("%H:%M:%S"),
    }


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/stats")
def api_stats():
    data = collect_stats()
    return Response(json.dumps(data), mimetype="application/json")


if __name__ == "__main__":
    psutil.cpu_percent(interval=0.5)
    print("[OK] System Monitor running at  http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
