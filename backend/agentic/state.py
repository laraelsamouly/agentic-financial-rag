"""
Graph state for the Agentic RAG financial advisor.

Everything stored here is JSON-serialisable (str / int / float / bool / list / dict)
so it can be persisted by the LangGraph checkpointer between HITL pauses.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

Route = Literal[
    "knowledge_query",      # general personal-finance question -> knowledge base
    "personal_data_query",  # question about the user's own plan / spending -> user data
    "hybrid_query",         # needs both the knowledge base and the user's data
    "plan_action",          # sensitive: modify the user's plan (needs approval)
    "general_chat",         # greetings / small talk / questions about the assistant
    "out_of_scope",         # unrelated or disallowed requests
]

DataSource = Literal["knowledge_base", "user_data", "both", "none"]
Complexity = Literal["simple", "complex"]
ReviewMode = Literal["always", "auto", "off"]


class AdvisorState(TypedDict, total=False):
    # ---------- Input ----------
    question: str
    plan_id: str | None
    review_mode: ReviewMode
    chat_history: list[dict]          # [{"role": "user"|"assistant", "content": str}]

    # ---------- Routing ----------
    effective_question: str           # question + any human clarifications
    route: Route
    data_source: DataSource
    complexity: Complexity
    route_reason: str
    needs_clarification: bool
    clarification_question: str
    clarification_needs_plan: bool
    clarification_count: int

    # ---------- Retrieval / self-correction loop ----------
    sub_queries: list[str]
    search_query: str
    query_history: list[str]
    documents: list[dict]             # latest retrieval (graded)
    relevant_documents: list[dict]    # accumulated relevant docs across attempts
    retrieval_attempts: int
    retrieval_feedback: str

    # ---------- Generation / evaluation loop ----------
    generation: str
    generation_attempts: int
    evaluation: dict
    eval_feedback: str
    quality_passed: bool

    # ---------- Human in the loop ----------
    review_decision: str              # approve | edit | reject
    reviewer_feedback: str
    review_rounds: int
    pending_action: dict
    action_result: dict

    # ---------- Output ----------
    final_answer: str
    status: str
    # every node appends one entry -> full, ordered execution trace for the UI
    trace: Annotated[list[dict], operator.add]


def initial_state(
    question: str,
    plan_id: str | None = None,
    review_mode: str = "auto",
    chat_history: list[dict] | None = None,
) -> AdvisorState:
    return AdvisorState(
        question=question.strip(),
        plan_id=plan_id or None,
        review_mode=review_mode if review_mode in ("always", "auto", "off") else "auto",
        chat_history=(chat_history or [])[-6:],
        effective_question=question.strip(),
        route="knowledge_query",
        data_source="knowledge_base",
        complexity="simple",
        route_reason="",
        needs_clarification=False,
        clarification_question="",
        clarification_needs_plan=False,
        clarification_count=0,
        sub_queries=[],
        search_query=question.strip(),
        query_history=[],
        documents=[],
        relevant_documents=[],
        retrieval_attempts=0,
        retrieval_feedback="",
        generation="",
        generation_attempts=0,
        evaluation={},
        eval_feedback="",
        quality_passed=False,
        review_decision="",
        reviewer_feedback="",
        review_rounds=0,
        pending_action={},
        action_result={},
        final_answer="",
        status="running",
        trace=[],
    )
