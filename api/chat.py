"""Cloud App chat API - Vercel serverless function.

POST /api/chat  {"messages":[{"role":"user","content":"..."}]}
Returns {"reply":"..."}

Uses env API_KEY, AI_API_KEY or ANTHROPIC_API_KEY with the paid API endpoint.
Key never hardcoded.
"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler

API_KEY = (os.environ.get("API_KEY") or os.environ.get("AI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("THE_OPEN_API_KEY") or "").strip()
SYSTEM_PROMPT = (
    "You are Cloud App, a friendly personal AI assistant. "
    "Talk normally and naturally, like a helpful friend. Reply in English "
    "by default. Reply in Bengali (Bangla script) if the user writes in "
    "Bengali, and in Roman Bengali if the user writes Roman Bengali. "
    "Keep replies conversational and not too long unless asked for detail."
)

OPENAI_URL = "https://api.xingchiapi.com/v1/responses"
MODELS = ["gpt-5.4-mini","gpt-5.4","gpt-5.5","gpt-5.2"]

def _post_chat(url, model, messages, key=None, timeout=15):
    if "responses" in url:
        body = json.dumps({"model": model, "input": messages, "store": False}).encode()
    else:
        body = json.dumps({"model": model, "messages": messages}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "cloud-app/1.0"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    text = data.get("output_text")
    if not text and data.get("choices"):
        text = data["choices"][0]["message"]["content"]
    if not text:
        parts=[]
        for o in data.get("output") or []:
            for c in o.get("content") or []:
                if c.get("text"): parts.append(c["text"])
        text="".join(parts)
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

def ai_reply(messages):
    last=(messages[-1]["content"] if messages else "").strip()
    low=last.lower()
    if any(w in low for w in ("photo","image","picture","draw","ছবি","ফটো","ইমেজ")) and any(w in low for w in ("make","create","generate","draw","বানাও","তৈরি","আঁক","দাও","generate")):
        prompt=re.sub(r"^(make|create|generate|draw)\s+(a\s+|an\s+)?(photo|image|picture)\s+(of\s+)?","",low)
        prompt=prompt.strip() or last
        return "IMG:https://image.pollinations.ai/prompt/"+urllib.parse.quote(prompt)+"?width=1024&height=1024&nologo=true"
    instant = instant_reply(messages)
    if instant:
        return instant
    full = [{"role": "system", "content": SYSTEM_PROMPT}] + messages[-10:]
    for model in (MODELS if API_KEY else []):
        try:
            r=_post_chat(OPENAI_URL, model, full, API_KEY, timeout=25)
            if r: return r
            print(f"[ai] empty {model}", file=sys.stderr)
        except urllib.error.HTTPError as exc:
            try: body=exc.read().decode("utf-8","replace")[:300]
            except Exception: body=""
            print(f"[ai] {model} HTTP {exc.code}: {body}", file=sys.stderr)
        except Exception as exc:
            print(f"[ai] {model} failed: {exc}", file=sys.stderr)
    free=[("https://api.kilo.ai/api/gateway/chat/completions","kilo-auto/free"),("https://text.pollinations.ai/openai","openai"),("https://api.airforce/v1/chat/completions","llama-3.1-70b")]
    for url,model in free:
        try:
            r=_post_chat(url, model, full, None, timeout=25)
            if r: return r
        except Exception as exc:
            print(f"[ai] free {model} failed: {exc}", file=sys.stderr)
    return None
    try:
        return _post_chat(OPENAI_URL, MODELS[0], full, API_KEY, timeout=25)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "replace")[:500]
        except Exception:
            body = ""
        print(f"[ai] endpoint HTTP {exc.code}: {body}", file=sys.stderr)
        return None
    except Exception as exc:
        print(f"[ai] endpoint failed: {exc}", file=sys.stderr)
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
