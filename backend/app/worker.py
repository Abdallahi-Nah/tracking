import os
import time
from datetime import datetime, timedelta, timezone

from . import db, telegram, whatsapp
from .ar import label_ar, place_ar, when
from .carriers import CARRIERS, track_any


STATUS_AR = {
    "new": "جديدة",
    "on ship": "في البحر",
    "available": "متاحة للاستلام",
    "delivered": "تم التسليم",
    "discharged": "تم تفريغها",
    "loaded": "تم تحميلها",
    "unknown": "غير معروفة",
}


def notify(contact: str, text: str):
    """يرسل التنبيه عبر تيليغرام (tg:<chat_id>) أو واتساب (رقم الهاتف)."""
    try:
        if contact.startswith("tg:"):
            telegram.send(contact[3:], text)
        else:
            whatsapp.send(contact, text)
    except Exception:
        pass  # فشل قناة واحدة لا يوقف التحديث


def build_message(number: str, status: str, ch: dict):
    """رسالة واحدة بكل التغييرات، أو None إذا لا جديد."""
    lines = []
    if ch["status_changed"]:
        lines.append(f"الحالة: {STATUS_AR.get((status or '').lower(), status)}")
    for e in sorted(ch["new_events"], key=lambda e: str(e.occurred_at))[-5:]:
        lines.append(f"• {label_ar(e.label)} · {place_ar(e.location)} · {when(e.occurred_at)}")
    if ch["eta_changed"]:
        lines.append(f"📅 تغيّر موعد الوصول المتوقع: {when(ch['eta'])}")
    return f"🚢 الحاوية {number}\n" + "\n".join(lines) if lines else None


# CMA CGM limite a 20 appels/heure: on ne relit une compagnie que si les donnees ont plus de N minutes
MIN_AGE = timedelta(minutes=int(os.getenv("REFRESH_MIN_MINUTES") or 30))
STALE_SWITCH = timedelta(hours=6)   # on ne bascule vers une source moins prioritaire qu'apres ce delai
RETRY_COOLDOWN = 300                # secondes entre deux essais quand la source echoue
RANK = {c.name: i for i, c in enumerate(CARRIERS)}  # plus petit = plus prioritaire
_last_try: dict = {}


def refresh(number: str, force: bool = False):
    meta = db.meta(number)
    now = datetime.now(timezone.utc)
    if meta and not force:
        if now - meta["updated_at"] < MIN_AGE:
            return True  # donnees recentes: on sert la base
        if time.time() - _last_try.get(number, 0) < RETRY_COOLDOWN:
            return True
    _last_try[number] = time.time()

    t = track_any(number)
    if not t:
        return None
    if meta and t.carrier != meta["carrier"]:
        lower_priority = RANK.get(t.carrier, 99) > RANK.get(meta["carrier"], 99)
        if lower_priority and now - meta["updated_at"] < STALE_SWITCH:
            return True  # la source principale est momentanement KO: on garde ses donnees
    sid, ch = db.save(t)
    text = build_message(number, t.status, ch)
    if text:
        for p in db.phones(sid):
            notify(p, text)
    return t


def refresh_all():
    n = 0
    for number in db.all_numbers():
        if refresh(number):
            n += 1
    return n
