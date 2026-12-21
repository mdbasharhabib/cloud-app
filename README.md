# Cloud App

An AI chat website. English is the primary language, with a বাংলা (Bangla)
switch. Ask questions and chat with the AI right in your browser — no
sign-up needed.

Live site: https://cloud-app-bot.vercel.app

## Features
- ChatGPT-style chat interface: message bubbles, typing indicator,
  suggestion chips, and a New chat button
- English primary, with a বাংলা / English language switch (your choice
  is remembered in your browser)
- Replies in the language you write — English, Bengali, or Roman Bengali
- Chat history saved in your browser (`localStorage`)
- Mobile responsive, works on any device

## How it works
- `index.html` — the chat page (single file, no dependencies)
- `api/chat.py` — a small serverless function that answers chat messages
  using an AI endpoint; if an `API_KEY` / `AI_API_KEY` environment
  variable is set it uses that first, otherwise free AI endpoints, with
  a friendly fallback reply if they are unreachable

## Deploy free on Vercel
1. Go to [vercel.com](https://vercel.com), **Add New → Project**, and
   import this GitHub repository (`cloud-app`). No build settings needed.
2. Optional: in **Settings → Environment Variables**, add `API_KEY`
   with your AI API key as the value.
3. **Deploy** — your AI chat site is live.

> ⚠️ Put API keys only in Vercel's Environment Variables — never in
> code, never in GitHub, and never share them with anyone.

## License
MIT
