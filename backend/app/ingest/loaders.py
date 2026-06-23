"""Loaders for the couple's documents.

Sources:
  - Venue/vendor contracts (PDF)            -> CONTRACT
  - Vendor email threads (.eml / pasted)    -> EMAIL
  - Guest list (CSV / XLSX)                 -> GUEST   (structured + text)
  - Budget sheet (CSV)                      -> BUDGET  (structured + text)
  - Relationship corpus:
      WhatsApp export (.txt)                -> CHAT
      iMessage export (.csv)                -> CHAT
      photo captions (.csv / .txt)          -> CAPTION
      milestones (.md)                      -> MILESTONE

PII policy: everything defaults to is_pii=True (fail-safe). Only explicitly
de-identified, generic content should be marked NON-PII by a caller.
"""

from __future__ import annotations

import csv
import email
import io
import re
from dataclasses import dataclass, field
from email import policy
from enum import Enum
from pathlib import Path
from typing import Any


class SourceType(str, Enum):
    CONTRACT = "contract"
    EMAIL = "email"
    GUEST = "guest"
    BUDGET = "budget"
    CHAT = "chat"
    CAPTION = "caption"
    MILESTONE = "milestone"
    OTHER = "other"


@dataclass
class IngestDoc:
    text: str
    source: str
    source_type: SourceType
    is_pii: bool = True  # fail-safe default
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Guest:
    name: str
    email: str = ""
    rsvp: str = "pending"  # yes | no | pending
    dietary: str = ""
    plus_one: str = ""  # name or "yes"/"no"/""
    table: str = ""

    def as_text(self) -> str:
        parts = [f"Guest: {self.name}"]
        if self.email:
            parts.append(f"email {self.email}")
        parts.append(f"RSVP {self.rsvp or 'pending'}")
        if self.dietary:
            parts.append(f"dietary: {self.dietary}")
        if self.plus_one:
            parts.append(f"plus-one: {self.plus_one}")
        if self.table:
            parts.append(f"table {self.table}")
        return ", ".join(parts)


@dataclass
class BudgetItem:
    category: str
    item: str
    estimated: float = 0.0
    actual: float = 0.0
    paid: bool = False
    vendor: str = ""

    def as_text(self) -> str:
        status = "paid" if self.paid else "unpaid"
        return (
            f"Budget [{self.category}] {self.item}"
            + (f" ({self.vendor})" if self.vendor else "")
            + f": estimated {self.estimated:.0f}, actual {self.actual:.0f}, {status}"
        )


# ---------------------------------------------------------------------------
# Contracts (PDF)
# ---------------------------------------------------------------------------
def load_pdf(path: str | Path, *, source_type: SourceType = SourceType.CONTRACT, is_pii: bool = True) -> IngestDoc:
    from pypdf import PdfReader

    path = Path(path)
    reader = PdfReader(str(path))
    pages = [(p.extract_text() or "") for p in reader.pages]
    return IngestDoc(
        text="\n\n".join(pages).strip(),
        source=path.name,
        source_type=source_type,
        is_pii=is_pii,
        metadata={"pages": len(pages), "path": str(path)},
    )


# ---------------------------------------------------------------------------
# Vendor emails (.eml or pasted text)
# ---------------------------------------------------------------------------
def load_email(path: str | Path, *, is_pii: bool = True) -> IngestDoc:
    raw = Path(path).read_bytes()
    return _parse_email(raw, source=Path(path).name, is_pii=is_pii)


def load_email_text(raw_text: str, *, source: str = "pasted-email", is_pii: bool = True) -> IngestDoc:
    return _parse_email(raw_text.encode("utf-8"), source=source, is_pii=is_pii)


def _parse_email(raw: bytes, *, source: str, is_pii: bool) -> IngestDoc:
    msg = email.message_from_bytes(raw, policy=policy.default)
    subject = str(msg.get("subject", "")).strip()
    sender = str(msg.get("from", "")).strip()
    to = str(msg.get("to", "")).strip()
    date = str(msg.get("date", "")).strip()
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_content()
                break
    else:
        body = msg.get_content() if msg.get_content_type() == "text/plain" else str(msg.get_payload())
    text = f"Subject: {subject}\nFrom: {sender}\nTo: {to}\nDate: {date}\n\n{body}".strip()
    return IngestDoc(
        text=text,
        source=subject or source,
        source_type=SourceType.EMAIL,
        is_pii=is_pii,
        metadata={"subject": subject, "from": sender, "to": to, "date": date},
    )


# ---------------------------------------------------------------------------
# Guest list (CSV / XLSX)
# ---------------------------------------------------------------------------
_GUEST_ALIASES = {
    "name": "name",
    "guest": "name",
    "full name": "name",
    "email": "email",
    "e-mail": "email",
    "rsvp": "rsvp",
    "attending": "rsvp",
    "dietary": "dietary",
    "dietary needs": "dietary",
    "diet": "dietary",
    "allergies": "dietary",
    "plus one": "plus_one",
    "plus-one": "plus_one",
    "plus_one": "plus_one",
    "+1": "plus_one",
    "table": "table",
    "table number": "table",
    "seat": "table",
}


def _norm_guest_row(row: dict[str, Any]) -> Guest:
    mapped: dict[str, str] = {}
    for key, value in row.items():
        if key is None:
            continue
        field_name = _GUEST_ALIASES.get(str(key).strip().lower())
        if field_name:
            mapped[field_name] = "" if value is None else str(value).strip()
    return Guest(
        name=mapped.get("name", ""),
        email=mapped.get("email", ""),
        rsvp=(mapped.get("rsvp", "") or "pending").lower(),
        dietary=mapped.get("dietary", ""),
        plus_one=mapped.get("plus_one", ""),
        table=mapped.get("table", ""),
    )


def load_guests(path: str | Path) -> tuple[list[Guest], list[IngestDoc]]:
    path = Path(path)
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        rows = _read_xlsx_rows(path)
    else:
        rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    guests = [_norm_guest_row(r) for r in rows]
    guests = [g for g in guests if g.name]
    docs = [
        IngestDoc(
            text=g.as_text(),
            source=f"guest:{g.name}",
            source_type=SourceType.GUEST,
            is_pii=True,
            metadata={"name": g.name, "rsvp": g.rsvp, "table": g.table},
        )
        for g in guests
    ]
    return guests, docs


def _read_xlsx_rows(path: Path) -> list[dict[str, Any]]:
    from openpyxl import load_workbook

    wb = load_workbook(filename=str(path), read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    try:
        header = [str(h).strip() if h is not None else "" for h in next(rows_iter)]
    except StopIteration:
        return []
    out: list[dict[str, Any]] = []
    for values in rows_iter:
        out.append({header[i]: values[i] for i in range(min(len(header), len(values)))})
    wb.close()
    return out


# ---------------------------------------------------------------------------
# Budget sheet (CSV): category,item,estimated,actual,paid,vendor
# ---------------------------------------------------------------------------
def load_budget(path: str | Path) -> tuple[list[BudgetItem], list[IngestDoc]]:
    path = Path(path)
    rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    items: list[BudgetItem] = []
    for r in rows:
        rl = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if not rl.get("item") and not rl.get("category"):
            continue
        items.append(
            BudgetItem(
                category=rl.get("category", ""),
                item=rl.get("item", ""),
                estimated=_to_float(rl.get("estimated")),
                actual=_to_float(rl.get("actual")),
                paid=str(rl.get("paid", "")).lower() in {"1", "true", "yes", "y", "paid"},
                vendor=rl.get("vendor", ""),
            )
        )
    docs = [
        IngestDoc(
            text=it.as_text(),
            source=f"budget:{it.category}:{it.item}",
            source_type=SourceType.BUDGET,
            is_pii=True,
            metadata={"category": it.category, "estimated": it.estimated, "actual": it.actual},
        )
        for it in items
    ]
    return items, docs


def _to_float(value: Any) -> float:
    if value is None:
        return 0.0
    s = re.sub(r"[^0-9.\-]", "", str(value))
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0


# ---------------------------------------------------------------------------
# Relationship corpus: WhatsApp / iMessage / captions / milestones
# ---------------------------------------------------------------------------
# WhatsApp: "12/03/22, 21:14 - Alex: message"  or  "[2022-03-12, 21:14:05] Alex: message"
_WA_LINE = re.compile(
    r"^\s*\[?(?P<ts>\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?)\]?\s*[-–]?\s*"
    r"(?P<sender>[^:]{1,60}):\s(?P<msg>.*)$"
)
_WA_SYSTEM = re.compile(r"end-to-end encrypted|changed the subject|added you|changed their phone number", re.I)


def load_whatsapp(path: str | Path, *, is_pii: bool = True) -> IngestDoc:
    return load_whatsapp_text(Path(path).read_text(encoding="utf-8"), source=Path(path).name, is_pii=is_pii)


def load_whatsapp_text(raw: str, *, source: str = "whatsapp", is_pii: bool = True) -> IngestDoc:
    lines: list[str] = []
    participants: set[str] = set()
    for line in raw.splitlines():
        m = _WA_LINE.match(line)
        if m:
            sender = m.group("sender").strip()
            msg = m.group("msg").strip()
            if _WA_SYSTEM.search(msg) or msg in {"<Media omitted>", "null"}:
                continue
            participants.add(sender)
            lines.append(f"{sender}: {msg}")
        elif lines and line.strip():
            lines[-1] += " " + line.strip()  # continuation of previous message
    return IngestDoc(
        text="\n".join(lines),
        source=source,
        source_type=SourceType.CHAT,
        is_pii=is_pii,
        metadata={"channel": "whatsapp", "participants": sorted(participants)},
    )


def load_imessage_csv(path: str | Path, *, is_pii: bool = True) -> IngestDoc:
    path = Path(path)
    rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    lines: list[str] = []
    participants: set[str] = set()
    for r in rows:
        rl = {(k or "").strip().lower(): v for k, v in r.items()}
        text = (rl.get("text") or rl.get("message") or rl.get("body") or "").strip()
        if not text:
            continue
        sender = (rl.get("sender") or rl.get("from") or rl.get("name") or "").strip()
        if not sender and "is_from_me" in rl:
            sender = "Me" if str(rl.get("is_from_me")).lower() in {"1", "true", "yes"} else "Them"
        sender = sender or "Unknown"
        participants.add(sender)
        lines.append(f"{sender}: {text}")
    return IngestDoc(
        text="\n".join(lines),
        source=path.name,
        source_type=SourceType.CHAT,
        is_pii=is_pii,
        metadata={"channel": "imessage", "participants": sorted(participants)},
    )


def load_captions(path: str | Path, *, is_pii: bool = True) -> list[IngestDoc]:
    """Photo captions. CSV (filename,caption[,date]) or one caption per line."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    docs: list[IngestDoc] = []
    if path.suffix.lower() == ".csv":
        for r in csv.DictReader(text.splitlines()):
            rl = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            caption = rl.get("caption") or rl.get("text") or ""
            if not caption:
                continue
            fname = rl.get("filename") or rl.get("file") or ""
            docs.append(
                IngestDoc(
                    text=caption,
                    source=f"caption:{fname or caption[:24]}",
                    source_type=SourceType.CAPTION,
                    is_pii=is_pii,
                    metadata={"filename": fname, "date": rl.get("date", "")},
                )
            )
    else:
        for i, line in enumerate(text.splitlines()):
            if line.strip():
                docs.append(
                    IngestDoc(
                        text=line.strip(),
                        source=f"caption:{i}",
                        source_type=SourceType.CAPTION,
                        is_pii=is_pii,
                    )
                )
    return docs


def load_milestones(path: str | Path, *, is_pii: bool = True) -> list[IngestDoc]:
    return load_milestones_text(Path(path).read_text(encoding="utf-8"), source=Path(path).name, is_pii=is_pii)


def load_milestones_text(raw: str, *, source: str = "milestones.md", is_pii: bool = True) -> list[IngestDoc]:
    """Split markdown into sections by heading; each section is a doc."""
    sections: list[tuple[str, list[str]]] = []
    current_title = "Milestones"
    current_body: list[str] = []
    for line in raw.splitlines():
        heading = re.match(r"^#{1,6}\s+(.*)$", line)
        if heading:
            if current_body:
                sections.append((current_title, current_body))
            current_title = heading.group(1).strip()
            current_body = []
        else:
            current_body.append(line)
    if current_body:
        sections.append((current_title, current_body))

    docs: list[IngestDoc] = []
    for title, body in sections:
        body_text = "\n".join(body).strip()
        if not body_text:
            continue
        docs.append(
            IngestDoc(
                text=f"{title}\n{body_text}",
                source=f"milestone:{title}",
                source_type=SourceType.MILESTONE,
                is_pii=is_pii,
                metadata={"title": title},
            )
        )
    return docs


def load_text(path: str | Path, *, source_type: SourceType = SourceType.OTHER, is_pii: bool = True) -> IngestDoc:
    """Generic plain-text / markdown loader."""
    path = Path(path)
    return IngestDoc(
        text=path.read_text(encoding="utf-8").strip(),
        source=path.name,
        source_type=source_type,
        is_pii=is_pii,
    )
