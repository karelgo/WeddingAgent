"""Story of Us API — generate, human-edit, approve, then reveal.

The public reveal (`GET /story/public`) returns 409 until the draft is approved.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.modules import story_of_us as story

router = APIRouter(prefix="/story", tags=["story-of-us"])


class ChapterIn(BaseModel):
    title: str
    body: str
    sources: list[str] = []


class QuizIn(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    source: str = ""


class EditIn(BaseModel):
    chapters: list[ChapterIn] | None = None
    quiz: list[QuizIn] | None = None


class ScoreIn(BaseModel):
    answers: dict[int, int]


@router.post("/generate")
def generate() -> dict:
    """(Private) Generate/regenerate the draft on the local PII route."""
    return story.generate_story().to_dict()


@router.get("/draft")
def get_draft() -> dict:
    """(Private) The full working draft, including quiz answers."""
    draft = story.get_store().get()
    if draft is None:
        raise HTTPException(status_code=404, detail="No story draft yet. POST /story/generate.")
    return draft.to_dict()


@router.put("/draft")
def edit_draft(body: EditIn) -> dict:
    """(Private) Apply human edits. This un-approves the draft."""
    try:
        return story.edit_story(
            chapters=[c.model_dump() for c in body.chapters] if body.chapters is not None else None,
            quiz=[q.model_dump() for q in body.quiz] if body.quiz is not None else None,
        ).to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/approve")
def approve() -> dict:
    """(Private) Approve the current draft for the public reveal."""
    try:
        return story.approve_story().to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/public")
def public() -> dict:
    """(Public reveal) Chapters + quiz WITHOUT answers. 409 until approved."""
    payload = story.get_public_story()
    if payload is None:
        raise HTTPException(status_code=409, detail="Story is not approved for the reveal yet.")
    return payload


@router.post("/quiz/score")
def score(body: ScoreIn) -> dict:
    """Score guest answers server-side (answers never leave the server in the reveal)."""
    try:
        return story.score_quiz(body.answers)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
