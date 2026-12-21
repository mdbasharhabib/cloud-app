"""Cloud App image API - Pollinations, watermark-free with free account key.

GET /api/image?prompt=a%20cat
If env POLLINATIONS_API_KEY is set, uses the authenticated Pollinations
endpoint with nologo=true (no watermark). Key stays server-side.
"""
import os, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler

KEY = (os.environ.get("POLLINATIONS_API_KEY") or "").strip()

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        prompt = (qs.get("prompt") or ["a beautiful scene"])[0][:500]
        q = urllib.parse.quote(prompt)
        if KEY:
            url = f"https://gen.pollinations.ai/image/{q}?model=flux&width=1024&height=1024&nologo=true"
            headers = {"Authorization": f"Bearer {KEY}", "User-Agent": "cloud-app/1.0"}
        else:
            url = f"https://image.pollinations.ai/prompt/{q}?width=1024&height=1024&nologo=true"
            headers = {"User-Agent": "cloud-app/1.0"}
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=55) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type") or "image/jpeg"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(data)
        except Exception:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(b"image failed")

    def log_message(self, *args):
        pass
