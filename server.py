#!/usr/bin/env python3
"""Open Lobby Board server. Python stdlib only. Port 2849."""
import os, sys, json, mimetypes, hashlib, time, threading, secrets, glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import lib.content as content
import lib.config as config
import lib.weather as weather
import lib.calendar as calendar
import lib.qr as qr

DATA_DIR = os.environ.get("OLB_DATA_DIR", os.path.join(HERE, "data"))
PUBLIC_DIR = os.path.join(HERE, "public")
IMAGES_DIR = os.path.join(PUBLIC_DIR, "images")
UPLOADS_DIR = os.path.join(IMAGES_DIR, "uploads")
PORT = int(os.environ.get("OLB_PORT", "2849"))
MAX_IMAGE_BYTES = 4 * 1024 * 1024

content.ensure_files(DATA_DIR)
os.makedirs(UPLOADS_DIR, exist_ok=True)

_TOKENS = set()  # in-memory session tokens (single process)

def _is_uploads_image(name: str) -> bool:
    # only allow deleting files that live under uploads/
    return name.startswith("uploads/") and ".." not in name and "/" not in name[8:]

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass  # quiet

    # --- helpers ---
    def _send(self, code, body=b"", ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; "
            "script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "connect-src 'self'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        h = self.headers.get("Authorization", "")
        if h.startswith("Bearer "):
            return h[7:] in _TOKENS
        return False

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0 or length > 2 * 1024 * 1024:
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return None

    # --- GET ---
    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p == "/" or p == "/staff":
            self._serve_html("index.html" if p == "/" else "staff.html")
            return
        if p == "/api/content":
            c = content.load_published(DATA_DIR)
            c["wifi"]["qrString"] = qr.wifi_qr_string(
                c["wifi"].get("ssid", ""), c["wifi"].get("password", ""),
                c["wifi"].get("security", "WPA"))
            cfg = config.load_config(DATA_DIR)
            c["boardName"] = cfg.get("board_name", "Open Lobby Board")
            self._send(200, c)
            return
        if p == "/api/weather":
            self._send(200, weather.fetch_weather(DATA_DIR))
            return
        if p == "/api/calendar":
            cfg = config.load_config(DATA_DIR)
            self._send(200, calendar.fetch_calendar(DATA_DIR, cfg.get("ics_url", "")))
            return
        if p == "/api/config":
            if not self._auth():
                self._send(401, {"error": "auth"}); return
            cfg = config.load_config(DATA_DIR)
            self._send(200, {
                "ics_url": cfg.get("ics_url", ""),
                "cal_tz": cfg.get("cal_tz", "America/Halifax"),
                "weather_lat": cfg.get("weather_lat", 46.10),
                "weather_lon": cfg.get("weather_lon", -60.75),
                "board_name": cfg.get("board_name", "Open Lobby Board")
            })
            return
        if p == "/api/images":
            if not self._auth():
                self._send(401, {"error": "auth"}); return
            bundled = []
            for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.gif"):
                bundled.extend(os.path.basename(f) for f in glob.glob(os.path.join(IMAGES_DIR, ext)))
            bundled = [f for f in bundled if not f.startswith("uploads/")]
            uploads = []
            if os.path.isdir(UPLOADS_DIR):
                uploads = ["uploads/" + f for f in os.listdir(UPLOADS_DIR) if os.path.isfile(os.path.join(UPLOADS_DIR, f))]
            self._send(200, {"bundled": bundled, "uploads": uploads})
            return
        if p == "/api/health":
            cfg = config.load_config(DATA_DIR)
            pub = content.load_published(DATA_DIR)

            def _check_cache(path, ttl):
                if not os.path.exists(path): return {"ok": False, "fetchedAt": None, "stale": False}
                try:
                    with open(path, encoding="utf-8") as f:
                        cache = json.load(f)
                    fetched = cache.get("fetchedAt")
                    if fetched and time.time() - fetched < ttl:
                        return {"ok": True, "fetchedAt": fetched, "stale": False}
                    return {"ok": True, "fetchedAt": fetched, "stale": True}
                except Exception:
                    return {"ok": False, "fetchedAt": None, "stale": False}

            weather_status = _check_cache(os.path.join(DATA_DIR, "weather-cache.json"), 600)
            calendar_status = _check_cache(os.path.join(DATA_DIR, "calendar-cache.json"), 300)

            uptime = ""
            try:
                with open("/proc/uptime", "r") as f:
                    uptime_sec = float(f.read().split()[0])
                    days = int(uptime_sec // 86400)
                    hours = int((uptime_sec % 86400) // 3600)
                    uptime = f"{days} days, {hours} hours" if days else f"{hours} hours"
            except Exception:
                uptime = ""

            self._send(200, {
                "boardName": cfg.get("board_name", "Open Lobby Board"),
                "publishedVersion": pub.get("version"),
                "publishedAt": pub.get("publishedAt"),
                "weather": weather_status,
                "calendar": calendar_status,
                "uptime": uptime
            })
            return
        if p == "/api/status":
            if not self._auth():
                self._send(401, {"error": "auth"}); return
            pub = content.load_published(DATA_DIR)
            self._send(200, {"publishedVersion": pub.get("version"),
                             "publishedAt": pub.get("publishedAt")})
            return
        # static files (css, js, fonts, images)
        self._serve_static(p)

    def _serve_html(self, name):
        path = os.path.join(PUBLIC_DIR, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain")

    def _serve_static(self, p):
        # prevent path traversal: require full == PUBLIC_DIR or a path
        # nested under it (PUBLIC_DIR + os.sep), so a sibling directory
        # whose name starts with "public" (e.g. publicevil/) cannot slip in.
        full = os.path.normpath(os.path.join(PUBLIC_DIR, p.lstrip("/")))
        if not (full == PUBLIC_DIR or full.startswith(PUBLIC_DIR + os.sep)):
            self._send(403, "forbidden", "text/plain"); return
        if os.path.isfile(full):
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                self._send(200, f.read(), ctype)
        else:
            self._send(404, "not found", "text/plain")

    # --- POST ---
    def do_POST(self):
        u = urlparse(self.path); p = u.path
        if p == "/api/login":
            body = self._read_json()
            if not body: self._send(400, {"error": "bad request"}); return
            cfg = config.load_config(DATA_DIR)
            if config.verify_password(body.get("password", ""), cfg.get("password_hash", "")):
                tok = config.make_token(); _TOKENS.add(tok)
                self._send(200, {"token": tok})
            else:
                self._send(401, {"error": "wrong password"})
            return
        # /api/image is multipart: must read rfile in _handle_upload, so
        # dispatch it BEFORE the shared _read_json() call that would exhaust
        # the body. Auth for image is header-only (body is multipart, no JSON).
        if p == "/api/image":
            if not self._auth():
                self._send(401, {"error": "auth"}); return
            self._handle_upload(); return
        # Auth: accept token via Authorization header OR JSON body "token" field.
        body = self._read_json() or {}
        if not (self._auth() or body.get("token") in _TOKENS):
            self._send(401, {"error": "auth"}); return
        if p == "/api/draft":
            c = body.get("content")
            if not isinstance(c, dict): self._send(400, {"error": "bad content"}); return
            problems = content.validate(c)
            if problems: self._send(400, {"error": "invalid", "problems": problems}); return
            content.save_draft(DATA_DIR, c); self._send(200, {"ok": True}); return
        if p == "/api/publish":
            pub = content.publish(DATA_DIR); self._send(200, {"ok": True, "version": pub["version"]}); return
        if p == "/api/restore":
            pub = content.restore(DATA_DIR); self._send(200, {"ok": True, "version": pub["version"]}); return
        if p == "/api/config":
            cfg = config.load_config(DATA_DIR)
            for key in ["ics_url", "cal_tz", "weather_lat", "weather_lon", "board_name"]:
                if key in body:
                    val = body[key]
                    if key in ("weather_lat", "weather_lon"):
                        try:
                            val = float(val)
                            if val != val:  # NaN check
                                continue
                        except (ValueError, TypeError):
                            continue
                    if key == "board_name" and not isinstance(val, str):
                        continue
                    cfg[key] = val
            config.save_config(DATA_DIR, cfg)
            self._send(200, {"ok": True})
            return
        self._send(404, {"error": "not found"})

    def _handle_upload(self):
        ctype = self.headers.get("Content-Type", "")
        if not ctype.startswith("multipart/form-data"):
            self._send(400, {"error": "expected multipart"}); return
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_IMAGE_BYTES + 1024:
            self._send(413, {"error": "file too large"}); return
        raw = self.rfile.read(length)
        # crude multipart parse: find filename and image bytes
        boundary = ctype.split("boundary=")[1].encode()
        parts = raw.split(b"--" + boundary)
        for part in parts:
            if b'filename="' not in part:
                continue
            header, _, filedata = part.partition(b"\r\n\r\n")
            filedata = filedata.rsplit(b"\r\n--", 1)[0]
            # Extract per-part Content-Type
            part_ctype = ""
            for line in header.split(b"\r\n"):
                if line.lower().startswith(b"content-type:"):
                    part_ctype = line.split(b":", 1)[1].strip().decode("utf-8", "ignore")
            signatures = (
                ("image/jpeg", ".jpg", filedata.startswith(b"\xff\xd8\xff")),
                ("image/png", ".png", filedata.startswith(b"\x89PNG\r\n\x1a\n")),
                ("image/gif", ".gif", filedata.startswith((b"GIF87a", b"GIF89a"))),
                (
                    "image/webp",
                    ".webp",
                    len(filedata) >= 12
                    and filedata.startswith(b"RIFF")
                    and filedata[8:12] == b"WEBP",
                ),
            )
            detected = next(
                ((mime, ext) for mime, ext, matches in signatures if matches),
                None,
            )
            if detected is None or not part_ctype.startswith(detected[0]):
                self._send(415, {"error": "unsupported media type"}); return
            name = ""
            for tok in header.split(b";"):
                tok = tok.strip()
                if tok.startswith(b'filename="'):
                    name = tok[10:-1].decode("utf-8", "ignore")
            if not name: continue
            safe = (
                "uploads/"
                + hashlib.sha256(name.encode() + str(time.time()).encode()).hexdigest()[:16]
                + detected[1]
            )
            path = os.path.join(IMAGES_DIR, safe)
            with open(path, "wb") as f: f.write(filedata)
            self._send(200, {"ok": True, "path": safe}); return
        self._send(400, {"error": "no file"})

    def do_DELETE(self):
        u = urlparse(self.path); qs = parse_qs(u.query)
        if not self._auth(): self._send(401, {"error": "auth"}); return
        name = (qs.get("name", [""])[0])
        if not _is_uploads_image(name):
            self._send(403, {"error": "can only delete uploaded images"}); return
        full = os.path.join(IMAGES_DIR, name)
        if os.path.isfile(full):
            os.remove(full); self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})

_SERVER = None
def start_server(block=True):
    global _SERVER
    _SERVER = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    if block:
        try: _SERVER.serve_forever()
        except KeyboardInterrupt: pass
    else:
        t = threading.Thread(target=_SERVER.serve_forever, daemon=True); t.start()

def stop_server():
    if _SERVER: _SERVER.shutdown()

if __name__ == "__main__":
    print(f"Open Lobby Board on http://0.0.0.0:{PORT}/  (staff: /staff)")
    start_server(block=True)
