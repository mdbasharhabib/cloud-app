#!/usr/bin/env python3
"""
Cloud App - Telegram AI chat bot.

A friendly personal-AI style bot: message it normally and it replies
conversationally, in Bengali or English, matching the language you use.

Setup:
    1. Create a bot with @BotFather on Telegram and copy the token.
    2. Set the token as an environment variable (never put it in code):
           export TELEGRAM_BOT_TOKEN="your-token-here"   # Linux/macOS
           set TELEGRAM_BOT_TOKEN=your-token-here        # Windows cmd
    3. Run:
           python bot.py

Optional environment variables:
    AI_API_KEY    API key for the AI text endpoint, if yours needs one.
    AI_ENDPOINT   Override the AI text endpoint. Default is the free
                  Pollinations text API: https://text.pollinations.ai/

No extra dependencies: Python 3 standard library only.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque

TOKEN = (os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOOEN") or "").strip()
AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
AI_ENDPOINT = os.environ.get("AI_ENDPOINT", "https://text.pollinations.ai/").strip()
AI_CHAT_ENDPOINT = os.environ.get(
    "AI_CHAT_ENDPOINT",
    "https://text.pollinations.ai/openai",
).strip()

API_BASE = "https://api.telegram.org/bot{token}/{method}"

SYSTEM_PROMPT = (
    "You are a friendly personal AI assistant chatting on Telegram. "
    "Talk normally and naturally, like a helpful friend. "
    "Always reply in the same language the user wrote in "
    "(Bengali if they write Bengali, English if they write English, "
    "and match Roman Bengali if they write that way). "
    "Keep replies conversational and not too long unless the user asks "
    "for detail. Be honest if you don't know something."
)

# Short per-chat memory so the conversation feels continuous.
HISTORY = defaultdict(lambda: deque(maxlen=12))


def is_bengali(text):
    return any("\u0980" <= ch <= "\u09ff" for ch in text)


def tg(method, params=None, timeout=40):
    """Call a Telegram Bot API method. Returns parsed JSON or None."""
    url = API_BASE.format(token=TOKEN, method=method)
    data = None
    headers = {}
    if params is not None:
        data = json.dumps(params).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # network hiccup, bad token, etc.
        print(f"[telegram] {method} failed: {exc}", file=sys.stderr)
        return None


def send_message(chat_id, text):
    """Send a message, splitting long text into Telegram-sized chunks."""
    for i in range(0, len(text), 4000):
        tg("sendMessage", {"chat_id": chat_id, "text": text[i:i + 4000]})


def ai_reply(chat_id, user_text):
    """Ask the free AI text endpoint. Returns reply text or None."""
    history = HISTORY[chat_id]
    headers = {"User-Agent": "cloud-app-bot/1.0", "Content-Type": "application/json"}
    if AI_API_KEY:
        headers["Authorization"] = f"Bearer {AI_API_KEY}"
    # Primary: POST OpenAI-compatible endpoint (GET breaks on Bengali/long prompts)
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for role, msg in history:
            messages.append({"role": "user" if role == "User" else "assistant", "content": msg})
        messages.append({"role": "user", "content": user_text})
        payload = {"model": "openai", "messages": messages}
        req = urllib.request.Request(AI_CHAT_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=50) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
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
    convo = "\n".join(f"{role}: {msg}" for role, msg in history)
    prompt = (f"{SYSTEM_PROMPT}\n\n" + (f"Conversation so far:\n{convo}\n\n" if convo else "")
              + f"User: {user_text}\nAssistant:")
    url = AI_ENDPOINT.rstrip("/") + "/" + urllib.parse.quote(prompt, safe="")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "cloud-app-bot/1.0", **({"Authorization": f"Bearer {AI_API_KEY}"} if AI_API_KEY else {})})
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", errors="replace").strip()
        if text.startswith("{"):
            try:
                data = json.loads(text)
                for key in ("response", "text", "reply", "content"):
                    if isinstance(data.get(key), str) and data[key].strip():
                        return data[key].strip()
            except json.JSONDecodeError:
                pass
        return text or None
    except Exception as exc:
        print(f"[ai] GET failed: {exc}", file=sys.stderr)
        return None


def fallback_reply(user_text):
    """Simple built-in replies when the AI endpoint is unreachable."""
    bn = is_bengali(user_text)
    low = user_text.lower()
    greetings = ("hi", "hello", "hey", "হাই", "হ্যালো", "হালো", "আসসালামু", "salam", "কেমন আছ", "কেমন আছো", "কেমন আছেন", "কি খবর", "কী খবর", "কেমন চলছে")
    thanks = ("thank", "ধন্যবাদ", "thanks")
    bye = ("bye", "বিদায়", "আল্লাহ হাফেজ")
    if any(g in low for g in greetings):
        return ("হ্যালো! কেমন আছো? আজ কী নিয়ে কথা বলতে চাও?" if bn
                else "Hello! How are you? What would you like to talk about?")
    if any(t in low for t in thanks):
        return "স্বাগতম! আর কিছু লাগলে বলো।" if bn else "You're welcome! Anything else?"
    if any(b in low for b in bye):
        return "আল্লাহ হাফেজ! আবার কথা হবে।" if bn else "Goodbye! Talk again soon."
    return ("দুঃখিত, এখন AI সার্ভারে পৌঁছাতে পারছি না। একটু পরে আবার চেষ্টা করো।"
            if bn else
            "Sorry, I can't reach the AI service right now. Please try again in a bit.")


def handle_message(message):
    chat_id = message.get("chat", {}).get("id")
    text = (message.get("text") or "").strip()
    if chat_id is None or not text:
        return

    if text.startswith("/start"):
        send_message(chat_id,
                     "হ্যালো! আমি তোমার personal AI। এমনি স্বাভাবিকভাবে কথা বলো, "
                     "আমি বাংলায় বা English-এ উত্তর দেব।\n\n"
                     "Hello! I'm your personal AI. Just talk normally and "
                     "I'll reply in Bengali or English.")
        return
    if text.startswith("/help"):
        send_message(chat_id,
                     "শুধু মেসেজ পাঠাও, আমি উত্তর দেব।\n"
                     "/start - শুরু করো\n/help - সাহায্য\n\n"
                     "Just send a message and I'll reply.\n"
                     "/start - start\n/help - help")
        return

    tg("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    reply = ai_reply(chat_id, text) or fallback_reply(text)
    HISTORY[chat_id].append(("User", text))
    HISTORY[chat_id].append(("Assistant", reply))
    send_message(chat_id, reply)


def main():
    if not TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN environment variable is not set.\n"
              "Create a bot with @BotFather, then run:\n"
              '  export TELEGRAM_BOT_TOKEN="your-token-here"\n'
              "  python bot.py", file=sys.stderr)
        sys.exit(1)

    me = tg("getMe")
    if not me or not me.get("ok"):
        print("Error: could not reach Telegram / token rejected. "
              "Check TELEGRAM_BOT_TOKEN and your internet connection.",
              file=sys.stderr)
        sys.exit(1)
    print(f"Bot @{me['result'].get('username', '?')} is running. Ctrl+C to stop.")

    offset = None
    while True:
        params = {"timeout": 30, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        result = tg("getUpdates", params, timeout=45)
        if not result or not result.get("ok"):
            time.sleep(3)  # brief pause before retrying after an error
            continue
        for update in result.get("result", []):
            offset = update["update_id"] + 1
            message = update.get("message")
            if message:
                try:
                    handle_message(message)
                except Exception as exc:
                    print(f"[bot] error handling message: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
