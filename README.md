# Cloud App

Free cloud storage web app using the Telegram Bot API.

Upload files from the browser and store them in your own Telegram chat or channel — no paid storage needed.

## Features
- Upload files to Telegram via `sendDocument`
- Download files back via `getFile`
- Bot token stored only in your browser (localStorage)
- Works on mobile and desktop

## Setup
1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the bot token.
2. Get your chat ID (message the bot, then check `getUpdates`, or use a channel ID).
3. Open `index.html`, enter token + chat ID, and upload.

## Limits
Telegram Bot API limits apply (bot uploads up to 50 MB).

## License
MIT
