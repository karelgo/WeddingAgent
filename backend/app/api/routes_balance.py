"""Partner balance API — compare two drafts by metrics, no model, no leakage.

Fully deterministic: nothing here calls a model or reveals one partner's words to
the other. It returns comparative stats, gaps, and any accidentally-shared lines.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings
from app.modules import balance

router = APIRouter(prefix="/balance", tags=["balance"])


class HarmonyIn(BaseModel):
    draft_a: str = ""
    draft_b: str = ""
    name_a: str = "Partner A"
    name_b: str = "Partner B"
    wpm: int | None = None


@router.post("/harmony")
def harmony(body: HarmonyIn) -> dict:
    wpm = body.wpm or get_settings().speaking_wpm
    return balance.harmony(
        body.draft_a, body.draft_b, name_a=body.name_a, name_b=body.name_b, wpm=wpm
    )
