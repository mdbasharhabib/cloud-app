"""Cloud App chat API - Vercel serverless function.

POST /api/chat  {"messages":[{"role":"user","content":"..."}]}
Returns {"reply":"..."}

Uses env API_KEY or AI_API_KEY with OpenAI-compatible endpoints,
falls back to free Pollinations. Key never hardcoded.
"""
import json, os, sys, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler

API_KEY = (os.environ.get("API_KEY") or os.environ.get("AI_API_KEY") or "").strip()
SYSTEM_PROMPT = (
    "You are Cloud App, a friendly personal AI assistant. "
    "Talk normally and naturally, like a helpful friend. Reply in English "
    "by default. Reply in Bengali (Bangla script) if the user writes in "
    "Bengali, and in Roman Bengali if the user writes Roman Bengali. "
    "Keep replies conversational and not too long unless asked for detail."
)

# (name, url, model, needs_key)
ENDPOINTS = [
    ("openai", "https://api.openai.com/v1/chat/completions", "gpt-4o-mini", True),
    ("pollinations", "https://text.pollinations.ai/openai", "openai", False),
    ("airforce", "https://api.airforce/v1/chat/completions", "llama-3.1-70b", False),
]

def _post_chat(url, model, messages, key=None, timeout=15):
    body = json.dumps({"model": model, "messages": messages}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "cloud-app/1.0"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    text = data["choices"][0]["message"]["content"]
    return text.strip() if isinstance(text, str) and text.strip() else None

def ai_reply(messages):
    full = [{"role": "system", "content": SYSTEM_PROMPT}] + messages[-20:]
    for name, url, model, needs_key in ENDPOINTS:
        if needs_key and not API_KEY:
            continue
        try:
            text = _post_chat(url, model, full, API_KEY if needs_key else None, timeout=20 if needs_key else 12)
            if text:
                return text
        except Exception as exc:
            print(f"[ai] {name} failed: {exc}", file=sys.stderr)
    # Last resort: Pollinations GET
    try:
        last = messages[-1]["content"] if messages else ""
        prompt = f"{SYSTEM_PROMPT}\n\nUser: {last}\nAssistant:"
        url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt, safe="")
        req = urllib.request.Request(url, headers={"User-Agent": "cloud-app/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            text = r.read().decode("utf-8", "replace").strip()
        if text and not text.startswith("{"):
            return text
    except Exception as exc:
        print(f"[ai] pollinations-get failed: {exc}", file=sys.stderr)
    return None

def fallback(messages):
    last = messages[-1]["content"] if messages else ""
    bn = any("\u0980" <= ch <= "\u09ff" for ch in last)
    low = last.lower()
    if any(g in low for g in ("hi", "hello", "hey", "হাই", "হ্যালো", "হালো",
                              "কেমন আছ", "কি খবর", "কী খবর", "আসসালামু", "salam")):
        return ("হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?" if bn
                else "Hello! How are you? What would you like to talk about?")
    return ("দুঃখিত, এখন AI সার্ভারে পৌঁছাতে পারছি না। একটু পরে আবার চেষ্টা করো।" if bn
            else "Sorry, I can't reach the AI service right now. Please try again in a bit.")

class handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, {"ok": True, "service": "Cloud App chat API"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._send(400, {"error": "bad request"})
        messages = []
        for m in data.get("messages") or []:
            if isinstance(m, dict) and m.get("role") in ("user", "assistant") \
                    and isinstance(m.get("content"), str) and m["content"].strip():
                messages.append({"role": m["role"], "content": m["content"][:8000]})
        if not messages:
            return self._send(400, {"error": "no messages"})
        reply = ai_reply(messages) or fallback(messages)
        self._send(200, {"reply": reply})

    def log_message(self, *args):
        pass
