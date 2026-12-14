"""
Conditional-edge functions.

They are pure functions of the state (no LLM / DB calls), which keeps the
control flow easy to unit-test (see tests/test_edges.py).
"""

from __future__ import annotations

from core.config import settings

from agentic.state import AdvisorState

RETRIEVAL_ROUTES = {"knowledge_query", "personal_data_query", "hybrid_query"}


def route_after_router(state: AdvisorState) -> str:
    """Conditional routing on intent, complexity and required data source."""
    if (
        state.get("needs_clarification")
        and state.get("clarification_count", 0) < settings.max_clarifications
    ):
        return "clarify"

    route = state.get("route", "knowledge_query")
    if route == "general_chat":
        return "general_chat"
    if route == "out_of_scope":
        return "out_of_scope"
    if route == "plan_action":
        return "propose_action"

    # Retrieval paths: complex or multi-source questions are decomposed first.
    if state.get("complexity") == "complex" or state.get("data_source") == "both":
        return "decompose"
    return "retrieve"


def route_after_grading(state: AdvisorState) -> str:
    """Self-correction loop #1: re-retrieve with a refined query if retrieval is weak."""
    relevant = state.get("relevant_documents", [])
    if len(relevant) >= settings.min_relevant_docs:
        return "generate"
    # retrieval_attempts counts retrievals already done (first try + retries)
    if state.get("retrieval_attempts", 0) <= settings.max_retrieval_retries:
        return "rewrite_query"
    return "generate"  # give up gracefully; the answer will state what is missing


def _review_or_finalize(state: AdvisorState) -> str:
    mode = state.get("review_mode", settings.default_review_mode)
    if mode == "off":
        return "finalize"
    # "always" mode, or a reviewer already rejected once -> they must see the revision
    if mode == "always" or state.get("review_rounds", 0) > 0:
        return "human_review"
    if mode == "auto" and not state.get("quality_passed", False):
        return "human_review"
    return "finalize"


def route_after_evaluation(state: AdvisorState) -> str:
    """Self-correction loop #2: regenerate / re-retrieve if the answer fails quality checks."""
    if state.get("quality_passed"):
        return _review_or_finalize(state)

    evaluation = state.get("evaluation", {}) or {}
    if evaluation.get("error"):
        # The evaluator itself failed: don't loop blindly, escalate instead
        return _review_or_finalize(state)

    grounded = evaluation.get("groundedness", 0.0) >= settings.groundedness_threshold
    relevant = evaluation.get("answer_relevance", 0.0) >= settings.relevance_threshold

    # Answer is grounded but incomplete -> the context is missing something -> search again
    if grounded and not relevant and state.get("retrieval_attempts", 0) <= settings.max_retrieval_retries:
        return "rewrite_query"

    # Hallucination / weak answer -> regenerate with evaluator feedback
    if state.get("generation_attempts", 0) <= settings.max_generation_retries:
        return "generate"

    # Retry budget exhausted -> hand over to a human (auto mode) or finish
    return _review_or_finalize(state)


MAX_REVIEW_ROUNDS = 3


def route_after_review(state: AdvisorState) -> str:
    decision = state.get("review_decision", "approve")
    if decision == "reject" and state.get("review_rounds", 0) < MAX_REVIEW_ROUNDS:
        return "generate"
    return "finalize"


def route_after_action_review(state: AdvisorState) -> str:
    action = state.get("pending_action", {}) or {}
    if action.get("approved"):
        return "apply_action"
    return "finalize"


def route_after_proposal(state: AdvisorState) -> str:
    action = state.get("pending_action", {}) or {}
    if action.get("valid"):
        return "approve_action"
    return "finalize"
