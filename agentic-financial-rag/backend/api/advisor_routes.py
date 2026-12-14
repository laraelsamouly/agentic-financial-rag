"""
Agentic RAG advisor endpoints.

POST /advisor/chat            start a run (blocking JSON)
POST /advisor/resume          resume a paused (HITL) run (blocking JSON)
POST /advisor/chat/stream     start a run, Server-Sent Events with live node trace
POST /advisor/resume/stream   resume a run, Server-Sent Events
GET  /advisor/state/{id}      current state of a run (e.g. after a page refresh)
GET  /advisor/graph           Mermaid source of the workflow
POST /advisor/ingest          rebuild the knowledge base (+ optionally all plans)
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agentic import service
from agentic.graph import get_mermaid

router = APIRouter(prefix="/advisor", tags=["advisor"])


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    plan_id: str | None = None
    review_mode: Literal["always", "auto", "off"] | None = None
    chat_history: list[ChatTurn] = Field(default_factory=list)


class ResumeRequest(BaseModel):
    thread_id: str
    # clarification: {"answer": "...", "plan_id": "..."}
    # answer review: {"action": "approve"|"edit"|"reject", "edited_answer": "...", "feedback": "..."}
    # action approval: {"approved": true|false, "new_value": "...", "comment": "..."}
    resume: dict[str, Any]


class IngestRequest(BaseModel):
    include_plans: bool = False


def _history(req: ChatRequest) -> list[dict]:
    return [t.model_dump() for t in req.chat_history]


def _ensure_paused(thread_id: str) -> None:
    state = service.get_run_state(thread_id)
    if state["status"] != "interrupted":
        raise HTTPException(409, f"Run {thread_id} is not waiting for human input.")


@router.post("/chat")
def chat(req: ChatRequest):
    try:
        return service.start_run(req.question, req.plan_id, req.review_mode, _history(req))
    except RuntimeError as exc:
        raise HTTPException(500, str(exc)) from exc


@router.post("/resume")
def resume(req: ResumeRequest):
    _ensure_paused(req.thread_id)
    return service.resume_run(req.thread_id, req.resume)


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    return StreamingResponse(
        service.stream_start(req.question, req.plan_id, req.review_mode, _history(req)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/resume/stream")
def resume_stream(req: ResumeRequest):
    _ensure_paused(req.thread_id)
    return StreamingResponse(
        service.stream_resume(req.thread_id, req.resume),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/state/{thread_id}")
def state(thread_id: str):
    result = service.get_run_state(thread_id)
    if not result["question"]:
        raise HTTPException(404, "Unknown thread_id")
    return result


@router.get("/graph")
def graph_mermaid():
    return {"mermaid": get_mermaid()}


@router.post("/ingest")
def ingest(req: IngestRequest):
    from rag.ingestion import ingest_knowledge_base

    result = {"knowledge_base_chunks": ingest_knowledge_base(reset=True)}
    if req.include_plans:
        from rag.user_data_indexer import index_all_plans

        result["plans_indexed"] = index_all_plans()
    return result
