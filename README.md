# Tiffany Telegram Bot

A small Telegram bot that provides limited public/reference information.

## Features
- `/start` — help message
- `/tg username` — constructs a public Telegram profile link
- `/phone +79991234567` — checks number format and general region/type metadata

The bot does **not** identify phone-number owners, search leaked databases, reveal private addresses, or collect hidden personal information.

## Deploy on Render

Create a **Web Service** connected to this GitHub repository.

- Runtime: Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn bot:app --host 0.0.0.0 --port $PORT`

Add environment variables in Render:

- `BOT_TOKEN` — token from @BotFather. Keep it secret.
- `WEBHOOK_SECRET` — a random secret of at least 16 characters. Do not reuse your Telegram token.

Render supplies `RENDER_EXTERNAL_URL` automatically. On startup, the app configures the Telegram webhook.

After deployment, open the service URL. A JSON status response with `"status": "ok"` means the web service is running.

## Important
Never commit bot tokens or secrets to GitHub. If a token is exposed, revoke it with @BotFather and generate a new one.
