from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Event:
    label: str
    location: str = ""
    occurred_at: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


@dataclass
class Tracking:
    number: str
    carrier: str
    status: str = "unknown"
    eta: Optional[str] = None
    events: list[Event] = field(default_factory=list)


class Carrier:
    name = "base"

    def track(self, number: str) -> Optional[Tracking]:
        """Return a Tracking in the common format, or None if not found."""
        raise NotImplementedError
