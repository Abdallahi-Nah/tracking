"""CMA CGM adapter: DCSA Track & Trace v2.2.0, endpoint GET /events.

Doc: https://api-portal.cma-cgm.com/product/operation.trackandtrace.v1
Public connection = API key. Les 2 valeurs ci-dessous sont a VERIFIER dans le
Swagger du portail (visible apres connexion), donc configurables par env:
  CMACGM_BASE_URL    (defaut: valeur supposee)
  CMACGM_KEY_HEADER  (defaut: KeyId)
"""
import os
import httpx
from .base import Carrier, Event, Tracking

DEFAULT_BASE = "https://apis.cma-cgm.net/operation/trackandtrace/v1"

CODE_LABELS = {
    "GTIN": "Gate in", "GTOT": "Gate out", "LOAD": "Loaded", "DISC": "Discharged",
    "STUF": "Stuffed", "STRP": "Stripped", "PICK": "Pick-up", "DROP": "Drop-off",
    "RSEA": "Resealed", "INSP": "Inspected", "ARRI": "Vessel arrived",
    "DEPA": "Vessel departed",
}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _parse_event(e: dict) -> Event:
    code = e.get("equipmentEventTypeCode") or e.get("transportEventTypeCode") or e.get("shipmentEventTypeCode") or ""
    label = CODE_LABELS.get(code, code or e.get("eventType", ""))
    cls = e.get("eventClassifierCode")  # ACT / PLN / EST
    if cls and cls != "ACT":
        label += " (planned)" if cls == "PLN" else " (estimated)"

    loc = e.get("eventLocation") or {}
    call = e.get("transportCall") or {}
    call_loc = call.get("location") or {}
    name = (
        loc.get("locationName")
        or call_loc.get("locationName")
        or loc.get("UNLocationCode")
        or call.get("UNLocationCode")
        or ""
    )
    return Event(
        label=label,
        location=name,
        occurred_at=e.get("eventDateTime"),
        lat=_num(loc.get("latitude") or call_loc.get("latitude")),
        lng=_num(loc.get("longitude") or call_loc.get("longitude")),
    )


class CmaCgm(Carrier):
    name = "cmacgm"

    def track(self, number):
        key = (os.getenv("CMACGM_KEY") or "").strip()
        if not key:
            return None
        base = (os.getenv("CMACGM_BASE_URL") or DEFAULT_BASE).strip().rstrip("/")
        header = (os.getenv("CMACGM_KEY_HEADER") or "KeyId").strip()

        r = httpx.get(
            f"{base}/events",
            params={"equipmentReference": number, "eventType": "EQUIPMENT,TRANSPORT"},
            headers={header: key, "Accept": "application/json"},
            timeout=20,
        )
        if r.status_code != 200:
            return None
        data = r.json()
        raw = data if isinstance(data, list) else data.get("events", [])
        events = [_parse_event(e) for e in raw]
        if not events:
            return None
        events.sort(key=lambda ev: ev.occurred_at or "")

        def is_future(ev):
            return "(planned)" in ev.label or "(estimated)" in ev.label

        def base(ev):
            return ev.label.replace(" (planned)", "").replace(" (estimated)", "")

        # CMA CGM renvoie aussi la version "prevue" d'un evenement deja realise: on l'enleve
        done = {(base(ev), ev.location) for ev in events if not is_future(ev)}
        events = [ev for ev in events if not (is_future(ev) and (base(ev), ev.location) in done)]

        actual = [ev for ev in events if not is_future(ev)]
        future = [ev for ev in events if is_future(ev)]
        status = (actual[-1] if actual else events[-1]).label
        # ETA = derniere arrivee prevue (port final), pas la prochaine escale
        eta = next((ev.occurred_at for ev in reversed(future) if "arriv" in ev.label.lower()), None)
        return Tracking(number, self.name, status=status, eta=eta, events=events)
