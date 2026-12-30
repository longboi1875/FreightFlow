"""Monthly hours and seniority for the fictional roster."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Driver:
    name: str
    seniority: int
    regular: float
    emergency: float = 0
    first_emergency: float = 0
    absence_credit: float = 0
    unavailable: str = ""

    @property
    def balance(self):
        return self.regular + self.emergency - self.first_emergency / 2 + self.absence_credit


ROSTER = (
    Driver("Driver 01", 1, 40),
    Driver("Driver 02", 2, 32, emergency=10, first_emergency=10),
    Driver("Driver 03", 3, 38.5),
    Driver("Driver 04", 4, 28, absence_credit=8),
    Driver("Driver 05", 5, 0, unavailable="On leave"),
)


def rank(drivers=ROSTER):
    remaining = [d for d in drivers if not d.unavailable]
    while remaining:
        floor = min(d.balance for d in remaining)
        eligible = (d for d in remaining if d.balance <= floor + 2)
        chosen = min(eligible, key=lambda d: d.seniority)
        reason = ("lowest hours" if chosen.balance == floor else
                  "most senior within 2 h of the lowest")
        yield chosen, reason
        remaining.remove(chosen)
