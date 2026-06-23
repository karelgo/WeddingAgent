"""Vow Assistant API — private. Surface moments, draft, and humanize.

There is deliberately NO finalize/publish/export endpoint: the tool drafts, the
human writes. Everything here runs on the local PII route.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.modules import vows

router = APIRouter(prefix="/vows", tags=["vow-assistant"])


class MomentsIn(BaseModel):
    query: str = ""


class DraftIn(BaseModel):
    moments: list[str]
    tone: float = 0.5  # 0 = playful, 1 = solemn
    words: int = 180
    kind: str = "vows"  # "vows" | "letter"


class HumanizeIn(BaseModel):
    text: str


@router.post("/moments")
def moments(body: MomentsIn) -> dict:
    return vows.surface_moments(body.query)


@router.post("/draft")
def draft(body: DraftIn) -> dict:
    return vows.draft_vows(moments=body.moments, tone=body.tone, words=body.words, kind=body.kind)


@router.post("/humanize")
def humanize(body: HumanizeIn) -> dict:
    return vows.humanize(body.text)


@router.get("/anti-ai-rules")
def anti_ai_rules() -> dict:
    """The generic (non-PII) style rules the humanize pass applies."""
    return {"rules": vows.ANTI_AI_VOICE_RULES}
