"""Unit tests for the conditional edges (pure functions, no LLM required)."""

from agentic import edges
from core.config import settings


def base(**overrides):
    state = {
        "route": "knowledge_query",
        "data_source": "knowledge_base",
        "complexity": "simple",
        "needs_clarification": False,
        "clarification_count": 0,
        "relevant_documents": [],
        "retrieval_attempts": 1,
        "generation_attempts": 1,
        "review_mode": "auto",
        "quality_passed": False,
        "evaluation": {},
        "review_rounds": 0,
    }
    state.update(overrides)
    return state


# ----- router -----
def test_router_paths():
    assert edges.route_after_router(base()) == "retrieve"
    assert edges.route_after_router(base(route="general_chat", data_source="none")) == "general_chat"
    assert edges.route_after_router(base(route="out_of_scope", data_source="none")) == "out_of_scope"
    assert edges.route_after_router(base(route="plan_action")) == "propose_action"
    assert edges.route_after_router(base(route="hybrid_query", data_source="both")) == "decompose"
    assert edges.route_after_router(base(complexity="complex")) == "decompose"


def test_router_clarification_and_budget():
    assert edges.route_after_router(base(needs_clarification=True)) == "clarify"
    exhausted = base(needs_clarification=True, clarification_count=settings.max_clarifications)
    assert edges.route_after_router(exhausted) == "retrieve"


# ----- retrieval loop -----
def test_grading_enough_docs_goes_to_generate():
    assert edges.route_after_grading(base(relevant_documents=[{"x": 1}])) == "generate"


def test_grading_retries_then_gives_up():
    assert edges.route_after_grading(base(retrieval_attempts=1)) == "rewrite_query"
    last = base(retrieval_attempts=settings.max_retrieval_retries + 1)
    assert edges.route_after_grading(last) == "generate"


# ----- evaluation loop -----
def good_eval():
    return {"groundedness": 0.95, "answer_relevance": 0.9}


def test_evaluation_pass_auto_mode_finalizes():
    assert edges.route_after_evaluation(base(quality_passed=True, evaluation=good_eval())) == "finalize"


def test_evaluation_pass_always_mode_reviews():
    state = base(quality_passed=True, evaluation=good_eval(), review_mode="always")
    assert edges.route_after_evaluation(state) == "human_review"


def test_evaluation_hallucination_regenerates():
    state = base(evaluation={"groundedness": 0.3, "answer_relevance": 0.9})
    assert edges.route_after_evaluation(state) == "generate"


def test_evaluation_incomplete_rereieves():
    state = base(evaluation={"groundedness": 0.9, "answer_relevance": 0.3})
    assert edges.route_after_evaluation(state) == "rewrite_query"


def test_evaluation_budget_exhausted_escalates_to_human():
    state = base(
        evaluation={"groundedness": 0.2, "answer_relevance": 0.2},
        generation_attempts=settings.max_generation_retries + 1,
        retrieval_attempts=settings.max_retrieval_retries + 1,
    )
    assert edges.route_after_evaluation(state) == "human_review"
    assert edges.route_after_evaluation({**state, "review_mode": "off"}) == "finalize"


def test_evaluator_error_escalates():
    state = base(evaluation={"error": "boom"})
    assert edges.route_after_evaluation(state) == "human_review"


# ----- HITL -----
def test_review_decisions():
    assert edges.route_after_review(base(review_decision="approve")) == "finalize"
    assert edges.route_after_review(base(review_decision="edit")) == "finalize"
    assert edges.route_after_review(base(review_decision="reject", review_rounds=1)) == "generate"
    assert edges.route_after_review(base(review_decision="reject", review_rounds=99)) == "finalize"


def test_revision_after_reject_is_shown_to_reviewer_again():
    state = base(quality_passed=True, evaluation=good_eval(), review_rounds=1)
    assert edges.route_after_evaluation(state) == "human_review"


def test_action_edges():
    assert edges.route_after_proposal(base(pending_action={"valid": True})) == "approve_action"
    assert edges.route_after_proposal(base(pending_action={"valid": False})) == "finalize"
    assert edges.route_after_action_review(base(pending_action={"approved": True})) == "apply_action"
    assert edges.route_after_action_review(base(pending_action={"approved": False})) == "finalize"
