from . import db, whatsapp
from .carriers import track_any


def refresh(number: str):
    t = track_any(number)
    if not t:
        return None
    sid, changed = db.save(t)
    if changed:
        for p in db.phones(sid):
            whatsapp.send(p, f"تحديث الحاوية {number}: {t.status}")
    return t


def refresh_all():
    n = 0
    for number in db.all_numbers():
        if refresh(number):
            n += 1
    return n
