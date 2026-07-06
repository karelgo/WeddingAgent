"""Critique / coach API — scores a draft and gives targeted feedback (no rewrite).

The draft is personal, so the coaching sentence runs on the local PII route.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.modules import critique

router = APIRouter(prefix="/critique", tags=["critique"])


class CritiqueIn(BaseModel):
    text: str
    kind: str = "vows"
    target_seconds: int = 120
    wpm: int | None = None


@router.post("")
def critique_draft(body: CritiqueIn) -> dict:
    wpm = body.wpm or get_settings().speaking_wpm
    return critique.critique(body.text, kind=body.kind, wpm=wpm, target_seconds=body.target_seconds)
