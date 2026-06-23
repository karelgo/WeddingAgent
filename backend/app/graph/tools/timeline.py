"""Timeline tools: countdown, key deadlines, day-of schedule, and open gaps.

Deadlines/schedule are seeded from the venue contract scenario; in a real
deployment these would be derived from ingested contracts + a planning sheet.
"""

from __future__ import annotations

from datetime import date

from app.config import get_settings
from app.graph.tools import rsvp
from app.ingest.sample import sample_budget


def _event_date() -> date:
    return date.fromisoformat(get_settings().event_date)


def countdown(today: date | None = None) -> int:
    """Days until the wedding (negative if in the past)."""
    today = today or date.today()
    return (_event_date() - today).days


# Key deadlines from the Sunset Terrace scenario.
_FIXED_DEADLINES = [
    ("Final venue balance due", date(2026, 7, 25)),
    ("Confirm final headcount to caterer (14 days prior)", date(2026, 8, 8)),
    ("Chase outstanding RSVPs", date(2026, 7, 15)),
    ("Settle remaining vendor balances", date(2026, 8, 15)),
]


def deadlines(today: date | None = None) -> list[dict]:
    today = today or date.today()
    out = [
        {"what": what, "due": due.isoformat(), "days_left": (due - today).days}
        for what, due in _FIXED_DEADLINES
    ]
    return sorted(out, key=lambda d: d["days_left"])


def day_schedule() -> list[dict]:
    return [
        {"time": "13:00", "label": "Vendor + coordinator load-in"},
        {"time": "15:00", "label": "Ceremony"},
        {"time": "15:45", "label": "Drinks + photos on the terrace"},
        {"time": "17:30", "label": "Dinner"},
        {"time": "20:00", "label": "Speeches + Story of Us reveal"},
        {"time": "21:00", "label": "Band + dancing"},
        {"time": "23:30", "label": "Carriages / shuttle departs"},
    ]


def gaps(today: date | None = None) -> dict:
    """What still needs doing: unpaid vendors, pending RSVPs, plus-one gaps,
    and the next upcoming deadlines."""
    today = today or date.today()
    unpaid = [
        {"item": it.item, "vendor": it.vendor or "(no vendor)", "outstanding": it.actual}
        for it in sample_budget()
        if not it.paid
    ]
    rs = rsvp.rsvp_summary()
    upcoming = [d for d in deadlines(today) if d["days_left"] >= 0][:4]
    return {
        "unpaid_vendors": unpaid,
        "pending_rsvps": {"count": rs["pending"], "names": rs["pending_names"]},
        "plus_one_unresolved": rsvp.plus_one_issues(),
        "upcoming_deadlines": upcoming,
    }
