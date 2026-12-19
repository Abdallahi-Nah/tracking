import os
import httpx
from .base import Carrier, Event, Tracking


class Maersk(Carrier):
    name = "maersk"

    def track(self, number):
        key = os.getenv("MAERSK_KEY")
        if not key:
            return None
        # TODO: verifier l'URL exacte dans le portail developer.maersk.com
        r = httpx.get(
            f"https://api.maersk.com/track-and-trace-private/events",
            params={"equipmentReference": number},
            headers={"Consumer-Key": key},
            timeout=15,
        )
        if r.status_code != 200:
            return None
        data = r.json().get("events", [])
        events = [
            Event(
                label=e.get("eventType", ""),
                location=(e.get("eventLocation") or {}).get("locationName", ""),
                occurred_at=e.get("eventDateTime"),
            )
            for e in data
        ]
        if not events:
            return None
        return Tracking(number, self.name, status=events[-1].label, events=events)
