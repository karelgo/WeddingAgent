"""Vow writing API — private. Surface moments, outline, draft, humanize, analyze,
translate. Everything that touches the couple's real content runs on the local
PII route (the gateway fails closed if it ever wouldn't).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.modules import analysis, vows

router = APIRouter(prefix="/vows", tags=["vows"])


class MomentsIn(BaseModel):
    query: str = ""


class OutlineIn(BaseModel):
    moments: list[str]
    tone: float = 0.5
    kind: str = "vows"


class DraftIn(BaseModel):
    moments: list[str]
    tone: float = 0.5  # 0 = playful, 1 = solemn
    words: int = 180
    kind: str = "vows"  # "vows" | "letter"
    structure: list[str] | None = None
    to_name: str = ""


class TextIn(BaseModel):
    text: str


class AnalyzeIn(BaseModel):
    text: str
    wpm: int | None = None


class TranslateIn(BaseModel):
    text: str
    language: str


@router.post("/moments")
def moments(body: MomentsIn) -> dict:
    return vows.surface_moments(body.query)


@router.post("/outline")
def outline(body: OutlineIn) -> dict:
    return vows.outline(moments=body.moments, tone=body.tone, kind=body.kind)


@router.post("/draft")
def draft(body: DraftIn) -> dict:
    return vows.draft_vows(
        moments=body.moments, tone=body.tone, words=body.words, kind=body.kind,
        structure=body.structure, to_name=body.to_name,
    )


@router.post("/humanize")
def humanize(body: TextIn) -> dict:
    return vows.humanize(body.text)


@router.post("/analyze")
def analyze(body: AnalyzeIn) -> dict[str, Any]:
    wpm = body.wpm or get_settings().speaking_wpm
    return analysis.analyze(body.text, wpm=wpm)


@router.post("/translate")
def translate(body: TranslateIn) -> dict:
    return vows.translate(body.text, language=body.language)


@router.get("/anti-ai-rules")
def anti_ai_rules() -> dict:
    """The generic (non-PII) style rules the humanize pass applies."""
    return {"rules": vows.ANTI_AI_VOICE_RULES}
