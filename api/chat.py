"""Cloud App chat API - Vercel serverless function.

POST /api/chat  {"messages":[{"role":"user","content":"..."}]}
Returns {"reply":"..."}

Uses env API_KEY or AI_API_KEY with OpenAI-compatible endpoints,
falls back to free Pollinations. Key never hardcoded.
"""
import concurrent.futures, json, os, re, sys, time, urllib.parse, urllib.request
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
    ("kilo", "https://api.kilo.ai/api/gateway/chat/completions", "kilo-auto/free", False),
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

GREETINGS = {
    "hi": "Hello! How are you? What would you like to talk about?",
    "hello": "Hello! How are you? What would you like to talk about?",
    "hey": "Hey! How are you? What would you like to talk about?",
    "hallo": "Hello! How are you? What would you like to talk about?",
    "how are you": "I'm doing great, thanks! How are you?",
    "how are you doing": "I'm doing great, thanks! How are you?",
    "good morning": "Good morning! How are you today?",
    "good afternoon": "Good afternoon! How are you today?",
    "good evening": "Good evening! How are you today?",
    "good night": "Good night! Sleep well.",
    "thanks": "You're welcome!",
    "thank you": "You're welcome!",
    "bye": "Bye! Talk to you soon.",
    "salam": "ওয়ালাইকুম আসসালাম! কেমন আছো?",
    "assalamu alaikum": "ওয়ালাইকুম আসসালাম! কেমন আছো?",
    "kemon acho": "আমি ভালো আছি! তুমি কেমন আছো?",
    "kemon aso": "আমি ভালো আছি! তুমি কেমন আছো?",
    "ki khobor": "ভালো আছি! তোমার কী খবর?",
    "হাই": "হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?",
    "হ্যালো": "হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?",
    "হালো": "হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?",
    "আসসালামু আলাইকুম": "ওয়ালাইকুম আসসালাম! কেমন আছো?",
    "কেমন আছো": "আমি ভালো আছি! তুমি কেমন আছো?",
    "কেমন আছ": "আমি ভালো আছি! তুমি কেমন আছো?",
    "কেমন আছেন": "আমি ভালো আছি! আপনি কেমন আছেন?",
    "কি খবর": "ভালো আছি! তোমার কী খবর?",
    "কী খবর": "ভালো আছি! তোমার কী খবর?",
    "কেমন চলছে": "ভালো চলছে! তোমার কেমন চলছে?",
    "শুভ সকাল": "শুভ সকাল! কেমন আছো?",
    "শুভ রাত্রি": "শুভ রাত্রি! ভালো ঘুম হোক।",
    "ধন্যবাদ": "তোমাকে স্বাগতম!",
    "বিদায়": "বিদায়! আবার কথা হবে।",
}

def instant_reply(messages):
    """Instant reply for a bare greeting, no AI call."""
    last = (messages[-1]["content"] if messages else "").strip().lower()
    last = re.sub(r"[\s\.,!\?\u0964\U0001F300-\U0001FAFF\u2600-\u27BF]+$", "", last).strip()
    last = re.sub(r"\s+", " ", last)
    return GREETINGS.get(last)

def _pollinations_get(messages, timeout=25):
    last = messages[-1]["content"] if messages else ""
    prompt = f"{SYSTEM_PROMPT}\n\nUser: {last}\nAssistant:"
    url = "https://text.pollinations.ai/" + urllib.parse.quote(prompt, safe="")
    req = urllib.request.Request(url, headers={"User-Agent": "cloud-app/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read().decode("utf-8", "replace").strip()
    return text if text and not text.startswith("{") else None

def ai_reply(messages):
    instant = instant_reply(messages)
    if instant:
        return instant
    full = [{"role": "system", "content": SYSTEM_PROMPT}] + messages[-10:]
    # Race all endpoints in parallel, 8s cap each, ~9s overall deadline:
    # first success wins, slow/failing ones never block the reply.
    jobs = []
    for name, url, model, needs_key in ENDPOINTS:
        if needs_key and not API_KEY:
            continue
        jobs.append((name, lambda u=url, m=model, k=needs_key:
                     _post_chat(u, m, full, API_KEY if k else None, timeout=25)))
    jobs.append(("pollinations-get", lambda: _pollinations_get(messages, timeout=25)))
    deadline = time.monotonic() + 28
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=len(jobs))
    try:
        pending = {pool.submit(fn): name for name, fn in jobs}
        while pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            done, pending = concurrent.futures.wait(
                pending, timeout=remaining,
                return_when=concurrent.futures.FIRST_COMPLETED)
            for fut in done:
                try:
                    text = fut.result()
                    if text:
                        return text
                except Exception as exc:
                    print(f"[ai] endpoint failed: {exc}", file=sys.stderr)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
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
