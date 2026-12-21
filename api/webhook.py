"""Cloud App - Telegram AI bot, Vercel webhook version.

Deploy on Vercel (free), set env var TELEGRAM_BOT_TOKEN in the Vercel
project settings, then point Telegram at this endpoint:
  https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<project>.vercel.app/api/webhook

Stdlib only. Token is read only from the environment, never hardcoded.
"""
import json, os, sys, urllib.parse, urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler

TOKEN = (os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOOEN") or "").strip()
AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
AI_ENDPOINT = os.environ.get("AI_ENDPOINT", "https://text.pollinations.ai/").strip()
AI_CHAT_ENDPOINT = os.environ.get(
    "AI_CHAT_ENDPOINT",
    "https://text.pollinations.ai/openai",
).strip()
SYSTEM_PROMPT = (
    "You are a friendly personal AI assistant chatting on Telegram. "
    "Talk normally and naturally, like a helpful friend. Always reply in "
    "the same language the user wrote in (Bengali if they write Bengali, "
    "English if they write English, and match Roman Bengali if they write "
    "that way). Keep replies conversational and not too long unless the "
    "user asks for detail. Be honest if you do not know something."
)
HISTORY = defaultdict(lambda: deque(maxlen=12))

def is_bengali(text):
    return any("\u0980" <= ch <= "\u09ff" for ch in text)

def tg(method, params):
    if not TOKEN:
        return None
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(params).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception as exc:
        print(f"[telegram] {method} failed: {exc}", file=sys.stderr)
        return None

def send(chat_id, text):
    for i in range(0, len(text), 4000):
        tg("sendMessage", {"chat_id": chat_id, "text": text[i:i+4000]})

def ai_reply(user_text, chat_id=None):
    headers = {"User-Agent": "cloud-app-bot/1.0", "Content-Type": "application/json"}
    if AI_API_KEY:
        headers["Authorization"] = f"Bearer {AI_API_KEY}"
    # Primary: POST OpenAI-compatible endpoint (GET breaks on Bengali/long prompts)
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if chat_id is not None:
            for role, message in HISTORY[chat_id]:
                messages.append({
                    "role": "user" if role == "User" else "assistant",
                    "content": message,
                })
        messages.append({"role": "user", "content": user_text})
        payload = {"model": "openai", "messages": messages}
        req = urllib.request.Request(AI_CHAT_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=50) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        content = data["choices"][0]["message"]["content"]
        if isinstance(content, list):
            content = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict)
            )
        content = content.strip() if isinstance(content, str) else ""
        if content:
            return content
    except Exception as exc:
        print(f"[ai] POST failed: {exc}", file=sys.stderr)
    # Fallback: old GET endpoint
    prompt = f"{SYSTEM_PROMPT}\n\nUser: {user_text}\nAssistant:"
    url = AI_ENDPOINT.rstrip("/") + "/" + urllib.parse.quote(prompt, safe="")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "cloud-app-bot/1.0", **({"Authorization": f"Bearer {AI_API_KEY}"} if AI_API_KEY else {})})
        with urllib.request.urlopen(req, timeout=45) as r:
            text = r.read().decode("utf-8", "replace").strip()
        if text.startswith("{"):
            try:
                data = json.loads(text)
                for k in ("response", "text", "reply", "content"):
                    if isinstance(data.get(k), str) and data[k].strip():
                        return data[k].strip()
            except json.JSONDecodeError:
                pass
        return text or None
    except Exception as exc:
        print(f"[ai] GET failed: {exc}", file=sys.stderr)
        return None

def fallback(user_text):
    bn, low = is_bengali(user_text), user_text.lower()
    if any(g in low for g in ("hi", "hello", "hey", "হাই", "হ্যালো", "হালো", "আসসালামু", "salam", "কেমন আছ", "কেমন আছো", "কেমন আছেন", "কি খবর", "কী খবর", "কেমন চলছে")):
        return "হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?" if bn else "Hello! How are you? What would you like to talk about?"
    if any(t in low for t in ("thank", "ধন্যবাদ")):
        return "স্বাগতম! আর কিছু লাগলে বলো।" if bn else "You're welcome! Anything else?"
    if any(b in low for b in ("bye", "বিদায়", "আল্লাহ হাফেজ")):
        return "আল্লাহ হাফেজ! আবার কথা হবে।" if bn else "Goodbye! Talk again soon."
    return ("দুঃখিত, এখন AI সার্ভারে পৌঁছাতে পারছি না। একটু পরে আবার চেষ্টা করো।" if bn
            else "Sorry, I can't reach the AI service right now. Please try again in a bit.")

def handle(update):
    msg = update.get("message") or update.get("edited_message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    text = (msg.get("text") or "").strip()
    if chat_id is None or not text:
        return
    if text.startswith("/start"):
        send(chat_id, "হ্যালো! আমি তোমার personal AI। এমনি স্বাভাবিকভাবে কথা বলো, আমি বাংলায় বা English-এ উত্তর দেব।\n\nHello! I'm your personal AI. Just talk normally and I'll reply in Bengali or English.")
    elif text.startswith("/help"):
        send(chat_id, "শুধু মেসেজ পাঠাও, আমি উত্তর দেব।\n/start - শুরু করো\n/help - সাহায্য\n\nJust send a message and I'll reply.\n/start - start\n/help - help")
    else:
        tg("sendChatAction", {"chat_id": chat_id, "action": "typing"})
        reply = ai_reply(text, chat_id) or fallback(text)
        HISTORY[chat_id].append(("User", text))
        HISTORY[chat_id].append(("Assistant", reply))
        send(chat_id, reply)

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"Cloud App Telegram webhook is running."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            update = json.loads(self.rfile.read(length) or b"{}")
            handle(update)
        except Exception as exc:
            print(f"[webhook] error: {exc}", file=sys.stderr)
        # Always 200 so Telegram does not retry endlessly.
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass
