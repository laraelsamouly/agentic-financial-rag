"""
Thin service layer between the FastAPI routes and the compiled graph.

One question = one LangGraph thread. The thread survives HITL pauses thanks to
the checkpointer, so the client can resume it later with `Command(resume=...)`.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any, Iterator

from langgraph.types import Command

from agentic.graph import get_advisor_graph
from agentic.nodes import _context_docs, _source_summary
from agentic.state import initial_state
from core.config import settings

RECURSION_LIMIT = 60


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": RECURSION_LIMIT}


def get_run_state(thread_id: str, latency_ms: float | None = None) -> dict:
    graph = get_advisor_graph()
    snapshot = graph.get_state(_config(thread_id))
    values: dict[str, Any] = snapshot.values or {}

    interrupts = [i.value for task in (snapshot.tasks or ()) for i in (task.interrupts or ())]
    paused = bool(interrupts)

    return {
        "thread_id": thread_id,
        "status": "interrupted" if paused else values.get("status", "unknown"),
        "interrupt": interrupts[0] if paused else None,
        "next_nodes": list(snapshot.next or ()),
        "question": values.get("question"),
        "plan_id": values.get("plan_id"),
        "route": values.get("route"),
        "data_source": values.get("data_source"),
        "complexity": values.get("complexity"),
        "route_reason": values.get("route_reason"),
        "sub_queries": values.get("sub_queries", []),
        "query_history": values.get("query_history", []),
        "retrieval_attempts": values.get("retrieval_attempts", 0),
        "generation_attempts": values.get("generation_attempts", 0),
        "clarification_count": values.get("clarification_count", 0),
        "evaluation": values.get("evaluation", {}),
        "quality_passed": values.get("quality_passed", False),
        "review_decision": values.get("review_decision", ""),
        "pending_action": values.get("pending_action", {}),
        "action_result": values.get("action_result", {}),
        "sources": _source_summary(_context_docs(values)) if values.get("documents") else [],
        "draft_answer": values.get("generation", ""),
        "final_answer": values.get("final_answer", ""),
        "trace": values.get("trace", []),
        "latency_ms": latency_ms,
    }


def start_run(
    question: str,
    plan_id: str | None = None,
    review_mode: str | None = None,
    chat_history: list[dict] | None = None,
    thread_id: str | None = None,
) -> dict:
    thread_id = thread_id or str(uuid.uuid4())
    state = initial_state(
        question, plan_id, review_mode or settings.default_review_mode, chat_history
    )
    start = time.perf_counter()
    get_advisor_graph().invoke(state, _config(thread_id))
    return get_run_state(thread_id, round((time.perf_counter() - start) * 1000, 1))


def resume_run(thread_id: str, resume_value: Any) -> dict:
    start = time.perf_counter()
    get_advisor_graph().invoke(Command(resume=resume_value), _config(thread_id))
    return get_run_state(thread_id, round((time.perf_counter() - start) * 1000, 1))


# --------------------------------------------------------------------------- #
# Server-Sent Events (live node-by-node progress for the UI)
# --------------------------------------------------------------------------- #
def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, default=str)}\n\n"


def _stream(graph_input: Any, thread_id: str) -> Iterator[str]:
    graph = get_advisor_graph()
    start = time.perf_counter()
    yield _sse({"type": "start", "thread_id": thread_id})
    try:
        for chunk in graph.stream(graph_input, _config(thread_id), stream_mode="updates"):
            for node_name, update in chunk.items():
                if node_name == "__interrupt__":
                    continue
                for entry in (update or {}).get("trace", []) if isinstance(update, dict) else []:
                    yield _sse({"type": "node", "node": node_name, "entry": entry})
        result = get_run_state(thread_id, round((time.perf_counter() - start) * 1000, 1))
        yield _sse({"type": "result", "result": result})
    except Exception as exc:  # noqa: BLE001
        yield _sse({"type": "error", "message": f"{type(exc).__name__}: {exc}"})


def stream_start(
    question: str,
    plan_id: str | None = None,
    review_mode: str | None = None,
    chat_history: list[dict] | None = None,
) -> Iterator[str]:
    thread_id = str(uuid.uuid4())
    state = initial_state(
        question, plan_id, review_mode or settings.default_review_mode, chat_history
    )
    return _stream(state, thread_id)


def stream_resume(thread_id: str, resume_value: Any) -> Iterator[str]:
    return _stream(Command(resume=resume_value), thread_id)
