from . import db, telegram, whatsapp
from .ar import label_ar, place_ar, when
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


def refresh(number: str):
    t = track_any(number)
    if not t:
        return None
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
