# Tiffany OSINT

Telegram bot for limited public-profile discovery and phone-number format metadata.

## Commands
- `/start` — instructions
- `/user username` — links to possible public profiles and search-engine queries for a username
- `/phone +79991234567` — numbering-plan region and number type

A suggested profile link is not proof that the account exists or belongs to the same person. Verify results manually.

## Privacy and safety
This project does not access private accounts, leaked databases, private messages, hidden phone-to-person mappings, home addresses, or other non-public personal data. Phone lookup is limited to numbering-plan metadata. Do not use the bot to harass, track, or profile people without permission.

## Render deployment
- Runtime: Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn bot:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/healthz`

Set Environment Variables in Render:
- `BOT_TOKEN` — Telegram token from @BotFather
- `WEBHOOK_SECRET` — random secret, at least 16 characters

Render supplies `RENDER_EXTERNAL_URL` automatically. Never commit tokens or secrets to GitHub.
