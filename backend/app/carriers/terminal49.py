"""Terminal49 adapter (agregateur: CMA CGM, MSC, Maersk...).

Doc / OpenAPI: https://terminal49.com/openapi.json  (base https://api.terminal49.com/v2)
Auth: header `Authorization: Token <key>`.

Flux:
1. Cherche un shipment deja suivi (GET /shipments?q=<numero>&include=containers).
2. Sinon cree une demande de suivi (POST /tracking_requests, SCAC auto-detecte)
   et renvoie None: les donnees arrivent apres quelques minutes, le cron les recupere.
3. Si trouve, lit les evenements (GET /containers/{id}/transport_events).

Plan gratuit: seule la creation de demande marche; la lecture demande l'essai
7 jours ou un plan payant (sinon 401, l'adaptateur renvoie None).
"""
import os
import httpx
from .base import Carrier, Event, Tracking

BASE = "https://api.terminal49.com/v2"


def _headers():
    return {
        "Authorization": f"Token {os.environ['TERMINAL49_KEY']}",
        "Content-Type": "application/vnd.api+json",
        "Accept": "application/vnd.api+json",
    }


def _label(code: str) -> str:
    # "container.transport.estimated.vessel_arrived" -> "Vessel arrived (estimated)"
    parts = (code or "").replace("container.transport.", "").split(".")
    est = "estimated" in parts
    name = parts[-1].replace("_", " ").capitalize()
    return f"{name} (estimated)" if est else name


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class Terminal49(Carrier):
    name = "terminal49"

    def track(self, number):
        if not os.getenv("TERMINAL49_KEY"):
            return None
        h = _headers()

        r = httpx.get(
            f"{BASE}/shipments",
            params={"q": number, "include": "containers"},
            headers=h,
            timeout=20,
        )
        if r.status_code != 200:  # 401 = plan gratuit sans lecture API
            return None
        body = r.json()
        shipments = body.get("data", [])

        if not shipments:
            self._create_request(number, h)
            return None

        ship = shipments[0]
        cont = next(
            (
                i
                for i in body.get("included", [])
                if i.get("type") == "container"
                and (i.get("attributes") or {}).get("number", "").upper() == number.upper()
            ),
            None,
        )
        if not cont:
            return None

        r = httpx.get(
            f"{BASE}/containers/{cont['id']}/transport_events",
            params={"include": "location"},
            headers=h,
            timeout=20,
        )
        if r.status_code != 200:
            return None
        ev_body = r.json()
        places = {
            (i["type"], i["id"]): i.get("attributes") or {}
            for i in ev_body.get("included", [])
        }

        events = []
        for e in ev_body.get("data", []):
            a = e.get("attributes") or {}
            loc_ref = ((e.get("relationships") or {}).get("location") or {}).get("data") or {}
            place = places.get((loc_ref.get("type"), loc_ref.get("id")), {})
            events.append(
                Event(
                    label=_label(a.get("event", "")),
                    location=place.get("name") or a.get("location_locode") or "",
                    occurred_at=a.get("timestamp"),
                    lat=_num(place.get("latitude")),
                    lng=_num(place.get("longitude")),
                )
            )
        events.sort(key=lambda ev: ev.occurred_at or "")

        c_attr = cont.get("attributes") or {}
        s_attr = ship.get("attributes") or {}
        status = (c_attr.get("current_status") or "").replace("_", " ") or (
            events[-1].label if events else "unknown"
        )
        eta = s_attr.get("pod_eta_at") or s_attr.get("destination_eta_at")
        return Tracking(number, self.name, status=status, eta=eta, events=events)

    def _create_request(self, number, h):
        httpx.post(
            f"{BASE}/tracking_requests",
            headers=h,
            json={
                "data": {
                    "type": "tracking_request",
                    "attributes": {
                        "request_type": "container",
                        "request_number": number,
                        "auto_detect_vocc_scac": True,
                    },
                }
            },
            timeout=20,
        )
