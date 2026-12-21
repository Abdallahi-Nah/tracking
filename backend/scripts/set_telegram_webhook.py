"""Active le webhook Telegram. Usage: python scripts/set_telegram_webhook.py https://tracking-api-delta.vercel.app
Lit TELEGRAM_BOT_TOKEN et TELEGRAM_WEBHOOK_SECRET dans backend/.env (rien n'est affiche)."""
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
token, secret = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_WEBHOOK_SECRET")
if len(sys.argv) != 2 or not token or not secret:
    sys.exit("Usage: set_telegram_webhook.py <URL_BACKEND> (et .env avec TELEGRAM_BOT_TOKEN + TELEGRAM_WEBHOOK_SECRET)")
r = httpx.post(
    f"https://api.telegram.org/bot{token}/setWebhook",
    json={"url": sys.argv[1].rstrip("/") + "/api/telegram", "secret_token": secret, "allowed_updates": ["message"]},
    timeout=15,
)
print(r.status_code, r.json().get("ok"), r.json().get("description"))
