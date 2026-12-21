import os
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

from . import cache, db, telegram, worker  # noqa: E402

app = FastAPI(title="Tracking API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class AlertIn(BaseModel):
    number: str
    phone: str  # format international: 22212345678


@app.get("/api/track/{number}")
def track(number: str, refresh: int = 0):
    number = number.strip().upper()
    if refresh:
        worker.refresh(number)  # relit la compagnie; si echec, on garde la base
    else:
        hit = cache.get(f"t:{number}")
        if hit:
            return hit
    if not db.get(number):
        if not worker.refresh(number):
            raise HTTPException(404, "Numero introuvable")
    data = db.get(number)
    cache.put(f"t:{number}", data)
    return data


@app.post("/api/alerts")
def alerts(a: AlertIn):
    if not db.add_alert(a.number.strip().upper(), a.phone):
        raise HTTPException(404, "Suis d'abord ce numero")
    return {"ok": True}


@app.get("/api/cron/refresh")
def cron(authorization: str = Header(default="")):
    if authorization != f"Bearer {os.getenv('CRON_SECRET')}":
        raise HTTPException(401)
    return {"updated": worker.refresh_all()}



@app.get("/api/telegram/info")
def telegram_info():
    """اسم البوت (ليس سرا) ليفتح الموقع رابط t.me الصحيح."""
    return {"username": os.getenv("TELEGRAM_BOT_USERNAME", "").lstrip("@") or None}


@app.post("/api/telegram")
async def telegram_webhook(req: Request, x_telegram_bot_api_secret_token: str = Header(default="")):
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET")
    if not secret or x_telegram_bot_api_secret_token != secret:
        raise HTTPException(401)
    msg = (await req.json()).get("message") or {}
    chat_id, text = (msg.get("chat") or {}).get("id"), (msg.get("text") or "").strip()
    if not chat_id or not text.startswith("/start"):
        return {"ok": True}
    parts = text.split(maxsplit=1)
    number = parts[1].strip().upper() if len(parts) > 1 else ""
    if not number:
        telegram.send(str(chat_id), "أهلاً 👋 افتح الموقع، تتبّع حاويتك، ثم اضغط «تنبيه عبر تيليغرام».")
    elif db.add_alert(number, f"tg:{chat_id}"):
        telegram.send(str(chat_id), f"✅ تم تفعيل التنبيهات للحاوية {number}. سأخبرك عند أي تغيّر في حالتها.")
    else:
        telegram.send(str(chat_id), f"لم أجد الحاوية {number}. تتبّعها أولاً على الموقع ثم أعد المحاولة.")
    return {"ok": True}
