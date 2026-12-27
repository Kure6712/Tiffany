"""Configuration is read from environment variables.

Required:
- BOT_TOKEN: token from @BotFather
- WEBHOOK_SECRET: random secret string, at least 16 characters

Render automatically provides RENDER_EXTERNAL_URL for a deployed web service.
"""
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL", "")
