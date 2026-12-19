#!/usr/bin/env python3
"""IUH MP3 Grabber - online website server (mobile + PC).

Sirf apni ya permission wali content ke liye.
Run local:  pip install -r requirements.txt  (ffmpeg bhi chahiye)
            python app.py
Hosting:    Dockerfile / render.yaml mojood hai (Render free waghera).
"""
import json, os, re, subprocess, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "downloads")
os.makedirs(DL, exist_ok=True)
PORT = int(os.environ.get("PORT", "8080"))
MAX_SECONDS = int(os.environ.get("MAX_SECONDS", "1800"))  # 30 minute
CLEAN_AFTER = 30 * 60
_sem = threading.Semaphore(1)  # free hosting (512MB) par aik waqt mein 1 conversion

ALLOWED_HOSTS = (
    "youtube.com", "youtu.be", "facebook.com", "fb.watch", "fb.com",
    "instagram.com", "tiktok.com", "twitter.com", "x.com",
    "vimeo.com", "soundcloud.com", "dailymotion.com",
)


def host_ok(url):
    try:
        h = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return any(h == a or h.endswith("." + a) for a in ALLOWED_HOSTS)


def cleanup():
    now = time.time()
    try:
        for f in os.listdir(DL):
            p = os.path.join(DL, f)
            if os.path.isfile(p) and now - os.path.getmtime(p) > CLEAN_AFTER:
                os.remove(p)
    except Exception:
        pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _headers(self, code, ctype, length, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self._headers(code, "application/json", len(body))
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self.send_json(200, {"ok": True, "service": "IUH MP3 Grabber"})
        if path in ("/", "/index.html"):
            with open(os.path.join(BASE, "index.html"), "rb") as f:
                body = f.read()
            self._headers(200, "text/html; charset=utf-8", len(body),
                          {"Cache-Control": "no-cache"})
            self.wfile.write(body)
            return
        static = {"/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
                  "/sw.js": ("sw.js", "application/javascript"),
                  "/icon-192.png": ("icon-192.png", "image/png"),
                  "/icon-512.png": ("icon-512.png", "image/png"),
                  "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png")}
        if path in static:
            fn, ctype = static[path]
            with open(os.path.join(BASE, fn), "rb") as f:
                body = f.read()
            extra = {"Cache-Control": "no-cache"} if path in ("/sw.js", "/manifest.webmanifest") else {"Cache-Control": "public, max-age=86400"}
            if path == "/sw.js":
                extra["Service-Worker-Allowed"] = "/"
            self._headers(200, ctype, len(body), extra)
            self.wfile.write(body)
            return
        if path == "/robots.txt":
            body=b"User-agent: *\nAllow: /\nSitemap: https://iuh-mp3-grabber.dockhosting.cloud/sitemap.xml\n"
            self._headers(200,"text/plain",len(body)); self.wfile.write(body); return
        if path == "/sitemap.xml":
            body=b'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://iuh-mp3-grabber.dockhosting.cloud/</loc><lastmod>2026-12-20</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url></urlset>'
            self._headers(200,"application/xml",len(body)); self.wfile.write(body); return
        if path.startswith("/downloads/"):
            name = os.path.basename(unquote(path[len("/downloads/"):]))
            fp = os.path.join(DL, name)
            if name.rsplit(".",1)[-1].lower() in ("mp3","m4a","wav") and os.path.isfile(fp):
                with open(fp, "rb") as f:
                    body = f.read()
                self._headers(200, "audio/mpeg", len(body), {
                    "Content-Disposition":
                        f"attachment; filename*=UTF-8''{quote(name)}"})
                self.wfile.write(body)
                return
        self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/convert":
            return self.send_json(404, {"error": "Not found"})
        if not _sem.acquire(blocking=False):
            return self.send_json(429, {"error": "Server busy hai, 1 minute baad try karein."})
        try:
            cleanup()
            length = int(self.headers.get("Content-Length", 0))
            if length > 10000:
                return self.send_json(413, {"error": "Request too large"})
            data = json.loads(self.rfile.read(length) or b"{}")
            url = str(data.get("url", "")).strip()
            quality = str(data.get("quality", "192"))
            if quality not in ("128", "192", "256", "320"):
                quality = "192"
            fmt = str(data.get("format", "mp3")).lower()
            if fmt not in ("mp3", "m4a", "wav"):
                fmt = "mp3"
            def _sec(v):
                try:
                    n = int(float(v)); return n if 0 <= n <= MAX_SECONDS else None
                except Exception:
                    return None
            t0, t1 = _sec(data.get("trim_start")), _sec(data.get("trim_end"))
            if re.match(r"^https?://", url):
                if not host_ok(url):
                    return self.send_json(400, {"error":
                        "Sahi YouTube / Facebook / Instagram / TikTok link dein."})
                target = url
            elif 2 <= len(url) <= 120:
                target = "ytsearch1:" + url  # keyword search, top sites jaisa
            else:
                return self.send_json(400, {"error": "Link paste karein ya song ka naam likhein."})
            job = uuid.uuid4().hex[:10]
            out = os.path.join(DL, f"%(title).60s-{job}.%(ext)s")
            cmd = [sys.executable, "-m", "yt_dlp", "-x", "--audio-format", fmt,
                   "--audio-quality", quality + "K", "--no-playlist",
                   "--max-filesize", "100M",
                   "--match-filter", f"duration <= {MAX_SECONDS}",
                   "--socket-timeout", "30", "--retries", "2",
                   "-o", out, target]
            if t0 is not None or t1 is not None:
                cmd[3:3] = ["--download-sections", f"*{t0 or 0}-{t1 if t1 else ''}", "--force-keyframes-at-cuts"]
            if os.environ.get("IUH_INSECURE") == "1":  # sirf local test VM cert masla
                cmd.insert(3, "--no-check-certificate")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            files = [f for f in os.listdir(DL) if job in f and f.rsplit(".",1)[-1].lower() in ("mp3","m4a","wav")]
            if r.returncode != 0 or not files:
                tail = (r.stderr or r.stdout or "").strip().splitlines()
                msg = tail[-1][:300] if tail else "Conversion failed"
                if "Sign in to confirm" in msg or "bot" in msg.lower():
                    msg = ("Site ne server ko bot samajh kar rok diya hai. "
                           "Ye hosting IP par kabhi hota hai; doosra link try karein.")
                elif "login" in msg.lower() or "private" in msg.lower():
                    msg = "Ye video private/login wali hai, public link dein."
                return self.send_json(502, {"error": msg})
            name = files[0]
            self.send_json(200, {
                "title": name.rsplit("-", 1)[0].replace("_", " "),
                "filename": name,
                "download_url": "/downloads/" + quote(name),
            })
        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "Time zyada lag gaya, chhota video try karein."})
        except Exception as e:
            self.send_json(500, {"error": str(e)[:300]})
        finally:
            _sem.release()


if __name__ == "__main__":
    print(f"IUH MP3 Grabber online chal raha hai: http://0.0.0.0:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
