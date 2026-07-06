"""Delivery coach API — reading time, breath marks, beats, teleprompter.

Deterministic and offline: no model call, nothing leaves the machine.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.modules import delivery

router = APIRouter(prefix="/delivery", tags=["delivery"])


class RehearseIn(BaseModel):
    text: str
    wpm: int | None = None


class TeleprompterIn(BaseModel):
    text: str
    max_words_per_line: int = 7


@router.post("/rehearse")
def rehearse(body: RehearseIn) -> dict:
    wpm = body.wpm or get_settings().speaking_wpm
    return delivery.rehearsal(body.text, wpm=wpm)


@router.post("/teleprompter")
def teleprompter(body: TeleprompterIn) -> dict:
    return delivery.teleprompter(body.text, max_words_per_line=body.max_words_per_line)
