"""Local calendar rules for the tide post office, independent of playback and chat."""

import json
from dataclasses import dataclass, replace
from datetime import date

ROUTES = ("moon", "sea")


@dataclass(frozen=True)
class PostOffice:
    pending: str = ""
    sent_on: date | None = None
    hinted: bool = False
    received: frozenset[str] = frozenset()

    def send(self, route: str, today: date) -> "PostOffice":
        if self.pending or route not in ROUTES or route in self.received:
            return self
        return PostOffice(pending=route, sent_on=today, received=self.received)

    def ready(self, today: date) -> bool:
        return self.sent_on is not None and today > self.sent_on

    def hint(self, today: date) -> "PostOffice":
        if self.hinted or not self.ready(today):
            return self
        return replace(self, hinted=True)

    def receive(self, route: str, today: date) -> "PostOffice":
        if route != self.pending or not self.ready(today):
            return self
        return PostOffice(received=self.received | {route})

    def dumps(self) -> str:
        pending = None
        if self.sent_on is not None:
            pending = {"route": self.pending, "sent_on": self.sent_on.isoformat(), "hinted": self.hinted}
        return json.dumps({"pending": pending, "received": sorted(self.received)})

    @classmethod
    def loads(cls, raw: str | None) -> "PostOffice":
        """Only a missing setting starts fresh. Never silently overwrite unreadable mail."""
        if raw is None or raw == "":
            return cls()
        if not isinstance(raw, str) or len(raw) > 1024:
            raise ValueError("Invalid post office record")
        record = json.loads(raw)
        if not isinstance(record, dict) or record.keys() != {"pending", "received"}:
            raise ValueError("Unknown post office record")
        received = record["received"]
        if (not isinstance(received, list) or any(route not in ROUTES for route in received)
                or len(received) != len(set(received))):
            raise ValueError("Invalid received mail")
        pending = record["pending"]
        if pending is None:
            return cls(received=frozenset(received))
        if not isinstance(pending, dict) or pending.keys() != {"route", "sent_on", "hinted"}:
            raise ValueError("Invalid pending mail")
        route = pending["route"]
        if (route not in ROUTES or route in received or not isinstance(pending["hinted"], bool)
                or not isinstance(pending["sent_on"], str)):
            raise ValueError("Invalid pending mail")
        sent_on = date.fromisoformat(pending["sent_on"])
        if sent_on.isoformat() != pending["sent_on"]:
            raise ValueError("Invalid send date")
        return cls(pending=route, sent_on=sent_on, hinted=pending["hinted"], received=frozenset(received))
