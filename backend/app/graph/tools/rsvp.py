"""Guest / RSVP tools over the structured guest list.

All guest data is PII -> any answer built from it stays on the local route.
"""

from __future__ import annotations

from collections import defaultdict

from app.ingest.loaders import Guest
from app.ingest.sample import sample_guests


def _guests(guests: list[Guest] | None) -> list[Guest]:
    return guests if guests is not None else sample_guests()


def rsvp_summary(guests: list[Guest] | None = None) -> dict:
    gs = _guests(guests)
    yes = [g for g in gs if g.rsvp == "yes"]
    no = [g for g in gs if g.rsvp == "no"]
    pending = [g for g in gs if g.rsvp not in {"yes", "no"}]
    # Attending headcount = confirmed guests + confirmed plus-ones (a named
    # plus-one or an explicit "yes").
    plus_ones = sum(
        1 for g in yes if g.plus_one and g.plus_one.lower() not in {"no", "0", "false"}
    )
    return {
        "total_invited": len(gs),
        "yes": len(yes),
        "no": len(no),
        "pending": len(pending),
        "plus_ones_confirmed": plus_ones,
        "attending_headcount": len(yes) + plus_ones,
        "pending_names": [g.name for g in pending],
    }


def dietary_breakdown(guests: list[Guest] | None = None) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for g in _guests(guests):
        if g.rsvp == "no":
            continue
        if g.dietary:
            out[g.dietary.lower()].append(g.name)
    return dict(out)


def plus_one_issues(guests: list[Guest] | None = None) -> list[str]:
    """Plus-ones that are confirmed in principle but missing a name."""
    issues = []
    for g in _guests(guests):
        if g.rsvp == "yes" and g.plus_one and g.plus_one.lower() in {"yes", "y", "true", "1"}:
            issues.append(g.name)
    return issues


def seating(guests: list[Guest] | None = None) -> dict:
    tables: dict[str, list[str]] = defaultdict(list)
    unseated: list[str] = []
    for g in _guests(guests):
        if g.rsvp != "yes":
            continue
        if g.table:
            tables[str(g.table)].append(g.name)
        else:
            unseated.append(g.name)
    return {"tables": dict(sorted(tables.items())), "unseated_attending": unseated}


def find_guest(name: str, guests: list[Guest] | None = None) -> Guest | None:
    name_l = name.strip().lower()
    for g in _guests(guests):
        if name_l in g.name.lower():
            return g
    return None
