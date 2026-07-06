"""Loaders for the couple's memories — the raw material vows are built from.

Sources (all personal, all PII):
  - Milestones (.md)                        -> MILESTONE  (how you met, the proposal…)
  - Freeform memory notes (.md / .txt)      -> MEMORY     (blank-line-separated blocks)
  - Photo captions (.csv / .txt)            -> CAPTION
  - WhatsApp export (.txt)                  -> CHAT
  - iMessage export (.csv)                  -> CHAT
  - Love letters / cards (.txt / .md)       -> LETTER
  - Answers from the guided interview       -> INTERVIEW  (added via ingest_memories)

PII policy: everything defaults to is_pii=True (fail-safe). Only explicitly
de-identified, generic content should be marked NON-PII by a caller. The vow
studio never sends any of this to a cloud route.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class SourceType(str, Enum):
    MILESTONE = "milestone"   # relationship milestones (how you met, the proposal…)
    MEMORY = "memory"         # freeform notes, one memory per block
    CAPTION = "caption"       # photo captions
    CHAT = "chat"             # message exports (WhatsApp / iMessage)
    LETTER = "letter"         # love letters, cards, old messages
    INTERVIEW = "interview"   # answers from the guided memory interview
    DRAFT = "draft"           # a vow draft in progress (not usually retrieved)
    OTHER = "other"


@dataclass
class IngestDoc:
    text: str
    source: str
    source_type: SourceType
    is_pii: bool = True  # fail-safe default
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Milestones (markdown, split by heading)
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Freeform memory notes — one memory per blank-line-separated block
# ---------------------------------------------------------------------------
def load_memory_notes(path: str | Path, *, is_pii: bool = True) -> list[IngestDoc]:
    return load_memory_notes_text(Path(path).read_text(encoding="utf-8"), source=Path(path).name, is_pii=is_pii)


def load_memory_notes_text(raw: str, *, source: str = "memories", is_pii: bool = True) -> list[IngestDoc]:
    """Split on blank lines; each block is one memory. Markdown bullets are also
    treated as one memory each so quick jotted lists work."""
    blocks: list[str] = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        block = block.strip()
        if not block:
            continue
        bullet_lines = [ln for ln in block.splitlines() if re.match(r"^\s*[-*]\s+", ln)]
        if bullet_lines and len(bullet_lines) == len(block.splitlines()):
            blocks.extend(re.sub(r"^\s*[-*]\s+", "", ln).strip() for ln in bullet_lines)
        else:
            blocks.append(block)
    docs: list[IngestDoc] = []
    for i, text in enumerate(b for b in blocks if b.strip()):
        docs.append(
            IngestDoc(
                text=text,
                source=f"memory:{i}",
                source_type=SourceType.MEMORY,
                is_pii=is_pii,
                metadata={"index": i},
            )
        )
    return docs


# ---------------------------------------------------------------------------
# Photo captions. CSV (filename,caption[,date]) or one caption per line.
# ---------------------------------------------------------------------------
def load_captions(path: str | Path, *, is_pii: bool = True) -> list[IngestDoc]:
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


# ---------------------------------------------------------------------------
# Message exports: WhatsApp / iMessage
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


# ---------------------------------------------------------------------------
# Generic text: love letters, cards, or any plain-text / markdown memory
# ---------------------------------------------------------------------------
def load_text(path: str | Path, *, source_type: SourceType = SourceType.OTHER, is_pii: bool = True) -> IngestDoc:
    path = Path(path)
    return IngestDoc(
        text=path.read_text(encoding="utf-8").strip(),
        source=path.name,
        source_type=source_type,
        is_pii=is_pii,
    )
