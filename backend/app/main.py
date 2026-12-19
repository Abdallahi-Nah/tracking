import os
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

from . import cache, db, worker  # noqa: E402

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

