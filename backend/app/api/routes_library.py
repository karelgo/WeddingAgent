"""Inspiration library API — traditions, templates, quotes, prompts.

Everything here is generic and non-personal (no PII), so it's safe to serve
freely and is the one area the app may later enrich via the NON-PII cloud route.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.modules import library

router = APIRouter(prefix="/library", tags=["library"])


@router.get("/traditions")
def traditions() -> dict:
    return {"traditions": library.list_traditions()}


@router.get("/traditions/{tid}")
def tradition(tid: str) -> dict:
    t = library.get_tradition(tid)
    if t is None:
        raise HTTPException(status_code=404, detail=f"Unknown tradition: {tid}")
    return t


@router.get("/templates")
def templates() -> dict:
    return {"templates": library.list_templates()}


@router.get("/templates/{tid}")
def template(tid: str) -> dict:
    t = library.get_template(tid)
    if t is None:
        raise HTTPException(status_code=404, detail=f"Unknown template: {tid}")
    return t


@router.get("/quotes")
def quotes(theme: str | None = None) -> dict:
    return {"quotes": library.quotes(theme)}


@router.get("/prompts")
def prompts(theme: str | None = None) -> dict:
    return {"prompts": library.prompts(theme)}


@router.get("/search")
def search(q: str = "") -> dict:
    return library.search(q)
