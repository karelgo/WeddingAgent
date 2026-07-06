"""Vow copilot endpoint — one supervisor turn, grounded in the couple's memories."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.graph.supervisor import run_turn

router = APIRouter(prefix="/copilot", tags=["copilot"])


class CopilotRequest(BaseModel):
    message: str
    session_id: str | None = None
    messages: list[dict[str, str]] | None = None


class CopilotResponse(BaseModel):
    result: str
    intent: str
    route_used: str
    pii_in_context: bool
    suggestions: list[dict[str, Any]]
    retrieved_docs: list[dict[str, Any]]
    session_id: str
    trace_id: str


@router.post("", response_model=CopilotResponse)
def copilot(req: CopilotRequest) -> CopilotResponse:
    out = run_turn(req.message, messages=req.messages, session_id=req.session_id)
    return CopilotResponse(
        result=out.get("result", ""),
        intent=out.get("intent", ""),
        route_used=out.get("route_used", ""),
        pii_in_context=bool(out.get("pii_in_context", False)),
        suggestions=out.get("suggestions", []),
        retrieved_docs=out.get("retrieved_docs", []),
        session_id=out.get("session_id", "") or (req.session_id or ""),
        trace_id=out.get("trace_id", ""),
    )
