"""Guided memory interview API — adaptive questions in, moments out.

Answers are the couple's real words, so `next` (adaptive follow-ups) and
`synthesize` run on the local PII route.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.modules import interview

router = APIRouter(prefix="/interview", tags=["interview"])


class Answer(BaseModel):
    theme: str = ""
    label: str = ""
    question: str = ""
    answer: str = ""


class AnswersIn(BaseModel):
    answers: list[Answer] = []


@router.get("/themes")
def themes() -> dict:
    return {"themes": interview.themes()}


@router.get("/start")
def start() -> dict:
    return {"questions": interview.starter_questions()}


@router.post("/next")
def next_question(body: AnswersIn) -> dict:
    return interview.next_question([a.model_dump() for a in body.answers])


@router.post("/synthesize")
def synthesize(body: AnswersIn) -> dict:
    return interview.synthesize_moments([a.model_dump() for a in body.answers])
