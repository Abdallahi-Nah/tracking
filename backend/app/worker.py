from . import db, telegram, whatsapp
from .carriers import track_any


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


def refresh(number: str):
    t = track_any(number)
    if not t:
        return None
    sid, changed = db.save(t)
    if changed:
        status = STATUS_AR.get((t.status or "").lower(), t.status)
        for p in db.phones(sid):
            notify(p, f"🚢 تحديث الحاوية {number}: {status}")
    return t


def refresh_all():
    n = 0
    for number in db.all_numbers():
        if refresh(number):
            n += 1
    return n
