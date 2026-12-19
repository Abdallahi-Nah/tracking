import os
import psycopg
from psycopg.rows import dict_row


def conn():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def save(t):
    """Save tracking. Return (shipment_id, status_changed)."""
    with conn() as c:
        old = c.execute("SELECT id, status FROM shipments WHERE number=%s", (t.number,)).fetchone()
        row = c.execute(
            """INSERT INTO shipments (number, carrier, status, eta, updated_at)
               VALUES (%s,%s,%s,%s, now())
               ON CONFLICT (number) DO UPDATE
               SET carrier=EXCLUDED.carrier, status=EXCLUDED.status,
                   eta=EXCLUDED.eta, updated_at=now()
               RETURNING id""",
            (t.number, t.carrier, t.status, t.eta),
        ).fetchone()
        for e in t.events:
            c.execute(
                """INSERT INTO events (shipment_id,label,location,lat,lng,occurred_at)
                   VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (row["id"], e.label, e.location, e.lat, e.lng, e.occurred_at),
            )
        return row["id"], bool(old and old["status"] != t.status)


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
