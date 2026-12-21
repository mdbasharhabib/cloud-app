# Cloud App

A Telegram-style cloud storage web app using the Telegram Bot API.

Chat list, message bubbles and a message box — just like Telegram — but your
files and notes are stored in your own Telegram chat or channel. No paid
storage, no server, a single HTML file with no dependencies.

## Features
- Telegram-style UI: chat list sidebar, chat window, message bubbles, input box
- Send text messages via `sendMessage`
- Send photos via `sendPhoto` and files via `sendDocument`
- Load recent messages sent to your bot via `getUpdates`
- Download files back via `getFile`
- Bangla / English language toggle
- Mobile responsive (chat list and chat switch like the Telegram app)
- Bot token and chat ID stored only in your browser (`localStorage`) —
  never sent anywhere except `api.telegram.org`

## Setup
1. In Telegram, message [@BotFather](https://t.me/BotFather), send `/newbot`,
   and copy the bot token.
2. Send any message to your new bot.
3. Find your chat ID: open `https://api.telegram.org/bot<token>/getUpdates`
   in a browser and copy `chat.id`.
4. Open `index.html`, tap ⚙️, enter the token and chat ID, and start chatting.

## AI Chat Bot (`bot.py`)
`bot.py` turns your Telegram bot into a friendly personal AI: message it
normally and it replies conversationally in Bengali or English, matching
your language. It long-polls the Telegram Bot API and uses a free AI text
endpoint (Pollinations by default), with simple built-in fallback replies
if the AI service is unreachable. Commands: `/start`, `/help`.

Run it (Python 3, no extra dependencies):

```bash
# 1. Create a bot with @BotFather and copy the token
# 2. Set the token as an environment variable
export TELEGRAM_BOT_TOKEN="your-token-here"   # Linux/macOS
#    set TELEGRAM_BOT_TOKEN=your-token-here    # Windows cmd
# 3. Start the bot
python bot.py
```

Optional: `AI_API_KEY` if your AI endpoint needs a key, and `AI_ENDPOINT`
to use a different AI text endpoint. Use `AI_CHAT_ENDPOINT` to override the
OpenAI-compatible POST endpoint.

> ⚠️ **Safety: never share your bot token with anyone, and never put it in
> code or commit it to GitHub.** Anyone with the token can fully control
> your bot. If a token ever leaks, revoke it immediately in @BotFather
> (`/revoke`) and generate a new one. The token is read only from the
> `TELEGRAM_BOT_TOKEN` environment variable.

## Limits
Telegram Bot API limits apply: bot uploads up to 50 MB, downloads up to 20 MB.
`getUpdates` only returns recent messages sent to the bot, so older history
shown in the app comes from this browser's local storage.

## License
MIT

## Deploy the AI bot free on Vercel (webhook, 24/7)
`api/webhook.py` is the same AI chat bot as a Vercel serverless function.
Telegram sends each message to it by webhook, so it works all day on
Vercel's free plan — no computer needs to stay on.

1. Go to [vercel.com](https://vercel.com), **Add New → Project**, and
   import this GitHub repository (`cloud-app`). No build settings needed.
2. In the Vercel project: **Settings → Environment Variables**, add
   `TELEGRAM_BOT_TOKEN` with your bot token as the value. (Optional:
   `AI_API_KEY`, `AI_ENDPOINT`.) Then **Deploy** (or redeploy).
3. Tell Telegram where to send messages — open this URL once in a
   browser, replacing `<TOKEN>` and `<project>`:
   `https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<project>.vercel.app/api/webhook`
   You should see `{"ok":true,...}`.
4. Message your bot on Telegram — it replies in Bengali or English.
   Commands: `/start`, `/help`.

> ⚠️ Put the token only in Vercel's Environment Variables — never in
> code, never in GitHub, and never share it with anyone.
