"""Hub: homepage, Courtside, server status, and any static app dropped in sites/."""
import json
import os
import re
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import sports

HERE = Path(__file__).parent
STATIC = HERE / "static"
SITES = Path(os.environ.get("SITES", "/sites"))
PAGES = {"/": "index.html", "/courtside": "courtside.html", "/style.css": "style.css",
         "/hub.js": "hub.js", "/courtside.js": "courtside.js", "/icon.svg": "icon.svg",
         "/manifest.webmanifest": "manifest.webmanifest"}
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
         ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}


def read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def temperature():
    values = []
    for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            v = int(read(zone).strip())
            values.append(v / 1000 if v > 1000 else v)
        except ValueError:
            pass
    return round(max(values), 1) if values else None


def status():
    mem = {k: int(v) for k, v in re.findall(r"^(\w+):\s+(\d+)", read("/proc/meminfo"), re.M)}
    total, free = mem.get("MemTotal", 0), mem.get("MemAvailable", 0)
    disk = shutil.disk_usage(SITES if SITES.exists() else "/")
    return {
        "ram_used": round((total - free) / 1048576, 2), "ram_total": round(total / 1048576, 2),
        "disk_used": round(disk.used / 1e9, 1), "disk_total": round(disk.total / 1e9, 1),
        "temp": temperature(), "load": float((read("/proc/loadavg").split() or [0])[0]),
        "cores": os.cpu_count(), "uptime": int(float((read("/proc/uptime").split() or [0])[0])),
    }


def apps():
    found = []
    if SITES.exists():
        for d in sorted(SITES.iterdir()):
            page = d / "index.html"
            if not d.name.startswith(".") and page.is_file():
                m = re.search(r"<title>(.*?)</title>", page.read_text(errors="replace"), re.S | re.I)
                found.append({"id": d.name, "title": (m.group(1).strip() if m else "") or d.name})
    on = [p.strip() for p in os.environ.get("PROFILES", "").split(",") if p.strip()]
    return {"sites": found, "profiles": on}


class Handler(SimpleHTTPRequestHandler):
    server_version, sys_version = "hub", ""

    def log_message(self, fmt, *args):
        if len(args) > 1 and str(args[1]).startswith("5"):
            super().log_message(fmt, *args)

    def reply(self, code, body, ctype, own=True):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        if own:
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, data, code=200):
        self.reply(code, json.dumps(data).encode(), "application/json")

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path in PAGES:
            f = STATIC / PAGES[path]
            return self.reply(200, f.read_bytes(), TYPES[f.suffix])
        if path == "/api/status":
            return self.json(status())
        if path == "/api/apps":
            return self.json(apps())
        if path.startswith("/api/sports/"):
            name = path.rsplit("/", 1)[1]
            return self.json(sports.get(name)) if name in sports.SOURCES else self.json({"error": "unknown"}, 404)
        if path.startswith("/apps/") and len(path) > 6:
            target = Path(self.translate_path(self.path)).resolve()
            root = SITES.resolve()
            hidden = any(p.startswith(".") for p in path.split("/"))
            if hidden or not target.is_relative_to(root):
                return self.send_error(404)
            return super().do_GET()
        self.send_error(404)

    do_HEAD = do_GET

    def translate_path(self, path):
        clean = urlsplit(path).path
        return super().translate_path(clean[5:] if clean.startswith("/apps/") else clean)


if __name__ == "__main__":
    handler = partial(Handler, directory=str(SITES))
    print("Hub ready on port 8090")
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8090))), handler).serve_forever()
