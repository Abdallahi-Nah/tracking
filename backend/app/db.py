import os
import psycopg
from psycopg.rows import dict_row


def conn():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def save(t):
    """Enregistre le suivi. Retourne (shipment_id, changes).
    changes = {first, status_changed, eta_changed, new_events} ; new_events = evenements reels (pas estimes) jamais vus."""
    from .ar import is_estimate

    with conn() as c:
        old = c.execute("SELECT id, status, eta, carrier FROM shipments WHERE number=%s", (t.number,)).fetchone()
        switched = bool(old and old["carrier"] != t.carrier)
        if switched:  # autre source: ses libelles different, on remplace l'historique (pas de doublons, pas d'alerte)
            c.execute("DELETE FROM events WHERE shipment_id=%s", (old["id"],))
        row = c.execute(
            """INSERT INTO shipments (number, carrier, status, eta, updated_at)
               VALUES (%s,%s,%s,%s, now())
               ON CONFLICT (number) DO UPDATE
               SET carrier=EXCLUDED.carrier, status=EXCLUDED.status,
                   eta=EXCLUDED.eta, updated_at=now()
               RETURNING id, eta""",
            (t.number, t.carrier, t.status, t.eta),
        ).fetchone()
        new_events = []
        for e in t.events:
            ins = c.execute(
                """INSERT INTO events (shipment_id,label,location,lat,lng,occurred_at)
                   VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id""",
                (row["id"], e.label, e.location, e.lat, e.lng, e.occurred_at),
            ).fetchone()
            if ins and not is_estimate(e.label):
                new_events.append(e)
        changes = {
            "first": old is None,
            "status_changed": bool(old and not switched and old["status"] != t.status),
            "eta_changed": bool(old and not switched and old["eta"] is not None and row["eta"] is not None and old["eta"] != row["eta"]),
            "new_events": [] if (old is None or switched) else new_events,
            "eta": row["eta"],
        }
        return row["id"], changes


def meta(number):
    """carrier + updated_at du suivi enregistre (ou None)."""
    with conn() as c:
        return c.execute("SELECT carrier, updated_at FROM shipments WHERE number=%s", (number,)).fetchone()


def get(number):
    with conn() as c:
        s = c.execute("SELECT * FROM shipments WHERE number=%s", (number,)).fetchone()
        if not s:
            return None
        s["events"] = c.execute(
            "SELECT label,location,lat,lng,occurred_at FROM events WHERE shipment_id=%s ORDER BY occurred_at",
            (s["id"],),
        ).fetchall()
        return s


def all_numbers():
    with conn() as c:
        return [r["number"] for r in c.execute("SELECT number FROM shipments")]


def phones(shipment_id):
    with conn() as c:
        return [r["phone"] for r in c.execute("SELECT phone FROM alerts WHERE shipment_id=%s", (shipment_id,))]


def add_alert(number, phone):
    with conn() as c:
        s = c.execute("SELECT id FROM shipments WHERE number=%s", (number,)).fetchone()
        if not s:
            return False
        c.execute("INSERT INTO alerts (shipment_id, phone) VALUES (%s,%s) ON CONFLICT DO NOTHING", (s["id"], phone))
        return True
