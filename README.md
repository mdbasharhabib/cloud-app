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

## Limits
Telegram Bot API limits apply: bot uploads up to 50 MB, downloads up to 20 MB.
`getUpdates` only returns recent messages sent to the bot, so older history
shown in the app comes from this browser's local storage.

## License
MIT
