"""
Node implementations for the Agentic RAG financial advisor graph.

Each node receives the current state and returns a partial update.
The `@traced` decorator appends one entry to `state["trace"]` so the UI can
show routing decisions, refinement steps and HITL pauses/resumes.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from functools import wraps
from typing import Callable

from langgraph.types import interrupt

from agentic import prompts
from agentic.schemas import (
    ActionProposal,
    AnswerEvaluation,
    DocGrades,
    RewrittenQuery,
    RouteDecision,
    SubQueries,
)
from agentic.state import AdvisorState
from core.config import settings
from rag.retriever import dedupe, search_knowledge_base, search_user_data
from services.llm_service import structured_call, text_call

ROUTE_TO_SOURCE = {
    "knowledge_query": "knowledge_base",
    "personal_data_query": "user_data",
    "hybrid_query": "both",
    "plan_action": "user_data",
    "general_chat": "none",
    "out_of_scope": "none",
}
PLAN_ROUTES = {"personal_data_query", "hybrid_query", "plan_action"}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def traced(node_name: str) -> Callable:
    """Time the node and append a trace entry built from the `_trace` key."""

    def decorator(fn: Callable[[AdvisorState], dict]) -> Callable[[AdvisorState], dict]:
        @wraps(fn)
        def wrapper(state: AdvisorState) -> dict:
            start = time.perf_counter()
            update = fn(state) or {}
            details = update.pop("_trace", {})
            update["trace"] = [
                {
                    "node": node_name,
                    "details": details,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 1),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            ]
            return update

        return wrapper

    return decorator


def _history_text(state: AdvisorState) -> str:
    turns = state.get("chat_history") or []
    return "\n".join(f"{t.get('role', 'user')}: {t.get('content', '')[:400]}" for t in turns) or "(none)"


def _context_docs(state: AdvisorState) -> list[dict]:
    """Documents passed to the generator (relevant ones, else best available)."""
    docs = state.get("relevant_documents") or []
    if not docs:
        docs = (state.get("documents") or [])[:3]
    return docs


def _format_context(docs: list[dict]) -> str:
    if not docs:
        return "(no documents were retrieved)"
    blocks = []
    for i, d in enumerate(docs, start=1):
        origin = "User plan data" if d["source_type"] == "user_data" else "Knowledge base"
        blocks.append(f"[S{i}] ({origin}: {d['title']})\n{d['content']}")
    return "\n\n".join(blocks)


def _source_summary(docs: list[dict]) -> list[dict]:
    return [
        {
            "tag": f"S{i}",
            "title": d["title"],
            "source": d["source"],
            "source_type": d["source_type"],
            "score": d.get("score"),
            "grade_score": d.get("grade_score"),
        }
        for i, d in enumerate(docs, start=1)
    ]


def heuristic_route(question: str, has_plan: bool) -> RouteDecision:
    """Keyword fallback used if the LLM router is unavailable."""
    q = question.lower()
    personal = bool(re.search(r"\b(my|me|i|mine)\b", q))
    finance_terms = (
        "budget", "save", "saving", "spend", "expense", "debt", "loan", "credit",
        "emergency", "income", "salary", "invest", "inflation", "interest", "goal",
        "progress", "money", "rent", "plan",
    )
    is_finance = any(t in q for t in finance_terms)

    if re.search(r"\b(change|update|set|increase|decrease|move|extend)\b", q) and personal and is_finance:
        route = "plan_action"
    elif re.fullmatch(r"\W*(hi|hello|hey|thanks|thank you|good (morning|evening))\W*", q) or "what can you do" in q:
        route = "general_chat"
    elif not is_finance:
        route = "out_of_scope"
    elif personal and any(t in q for t in ("how can", "should i", "advice", "improve", "faster", "enough")):
        route = "hybrid_query"
    elif personal:
        route = "personal_data_query"
    else:
        route = "knowledge_query"

    return RouteDecision(
        route=route,
        data_source=ROUTE_TO_SOURCE[route],
        complexity="complex" if q.count("?") > 1 or " and " in q else "simple",
        needs_clarification=False,
        clarification_question="",
        reasoning="Keyword-based fallback routing (LLM router unavailable).",
    )


def _list_plans() -> list[dict]:
    try:
        from database.database import SessionLocal
        from database.repositories import PlanRepository

        db = SessionLocal()
        try:
            return [
                {"id": str(p.id), "goal": p.goal, "target_amount": p.target_amount}
                for p in PlanRepository.get_all(db)
            ]
        finally:
            db.close()
    except Exception:  # noqa: BLE001
        return []


# --------------------------------------------------------------------------- #
# Routing
# --------------------------------------------------------------------------- #
@traced("router")
def router_node(state: AdvisorState) -> dict:
    question = state["effective_question"]
    has_plan = bool(state.get("plan_id"))

    try:
        decision = structured_call(
            RouteDecision,
            prompts.ROUTER_SYSTEM,
            prompts.ROUTER_USER.format(
                history=_history_text(state), has_plan=has_plan, question=question
            ),
            fast=True,
        )
        method = "llm"
    except Exception as exc:  # noqa: BLE001
        decision = heuristic_route(question, has_plan)
        method = f"heuristic ({type(exc).__name__})"

    route = decision.route
    needs_clarification = decision.needs_clarification and route != "out_of_scope"
    # A vague money question is a finance request, not small talk -> clarify, then retrieve
    if needs_clarification and route == "general_chat":
        route = "knowledge_query"
    clarification_question = decision.clarification_question
    needs_plan = False

    # Personal routes need a plan to scope retrieval -> ask the human which one.
    if route in PLAN_ROUTES and not has_plan:
        needs_clarification = True
        needs_plan = True
        clarification_question = (
            "This question is about your own financial plan. "
            "Which plan should I use? (You can also add any extra detail.)"
        )

    if needs_clarification and not clarification_question:
        clarification_question = "Could you give me a bit more detail about what you need?"

    # Clarification budget exhausted -> degrade gracefully instead of looping.
    count = state.get("clarification_count", 0)
    if needs_clarification and count >= settings.max_clarifications:
        needs_clarification = False
        if needs_plan:
            route = "knowledge_query"

    return {
        "route": route,
        "data_source": ROUTE_TO_SOURCE[route],
        "complexity": decision.complexity,
        "route_reason": decision.reasoning,
        "needs_clarification": needs_clarification,
        "clarification_question": clarification_question,
        "clarification_needs_plan": needs_plan,
        "search_query": question,
        "_trace": {
            "route": route,
            "data_source": ROUTE_TO_SOURCE[route],
            "complexity": decision.complexity,
            "needs_clarification": needs_clarification,
            "reasoning": decision.reasoning,
            "method": method,
        },
    }


@traced("clarify")
def clarify_node(state: AdvisorState) -> dict:
    """HITL #1 — pause BEFORE retrieval and ask the user to clarify."""
    needs_plan = state.get("clarification_needs_plan", False)
    response = interrupt(
        {
            "type": "clarification",
            "question": state.get("clarification_question", ""),
            "original_question": state.get("question", ""),
            "needs_plan": needs_plan,
            "plans": _list_plans() if needs_plan else [],
        }
    )

    if isinstance(response, str):
        response = {"answer": response}
    response = response or {}
    answer = (response.get("answer") or "").strip()
    plan_id = response.get("plan_id") or state.get("plan_id")

    effective = state["effective_question"]
    if answer:
        effective += f"\n(User clarification: {answer})"

    return {
        "effective_question": effective,
        "plan_id": plan_id,
        "clarification_count": state.get("clarification_count", 0) + 1,
        "needs_clarification": False,
        "_trace": {"hitl": "resumed", "answer": answer, "plan_id": plan_id},
    }


# --------------------------------------------------------------------------- #
# Non-retrieval branches
# --------------------------------------------------------------------------- #
@traced("general_chat")
def general_chat_node(state: AdvisorState) -> dict:
    try:
        reply = text_call(
            prompts.GENERAL_CHAT_SYSTEM,
            f"Conversation so far:\n{_history_text(state)}\n\nUser: {state['effective_question']}",
            fast=True,
        )
    except Exception:  # noqa: BLE001
        reply = (
            "Hi! I'm your AI Financial Planner assistant. I can explain budgeting and saving "
            "concepts, answer questions about your plan and weekly progress, and update your "
            "plan after you approve the change."
        )
    return {"generation": reply, "_trace": {"retrieval": "skipped"}}


@traced("out_of_scope")
def out_of_scope_node(state: AdvisorState) -> dict:
    return {
        "generation": prompts.OUT_OF_SCOPE_MESSAGE,
        "_trace": {"retrieval": "skipped", "reason": state.get("route_reason", "")},
    }


# --------------------------------------------------------------------------- #
# Retrieval + self-correction loop
# --------------------------------------------------------------------------- #
@traced("decompose")
def decompose_node(state: AdvisorState) -> dict:
    question = state["effective_question"]
    try:
        result = structured_call(
            SubQueries,
            prompts.DECOMPOSE_SYSTEM,
            prompts.DECOMPOSE_USER.format(question=question, data_source=state["data_source"]),
            fast=True,
        )
        queries = [q.strip() for q in result.queries if q.strip()][:3]
    except Exception:  # noqa: BLE001
        queries = []
    if not queries:
        queries = [question]
    return {"sub_queries": queries, "_trace": {"sub_queries": queries}}


@traced("retrieve")
def retrieve_node(state: AdvisorState) -> dict:
    attempt = state.get("retrieval_attempts", 0)
    if attempt == 0 and state.get("sub_queries"):
        queries = state["sub_queries"]
    else:
        queries = [state.get("search_query") or state["effective_question"]]

    data_source = state.get("data_source", "knowledge_base")
    plan_id = state.get("plan_id")
    docs: list[dict] = []
    for q in queries:
        if data_source in ("knowledge_base", "both"):
            docs += search_knowledge_base(q)
        if data_source in ("user_data", "both") and plan_id:
            docs += search_user_data(q, plan_id)

    docs = dedupe(docs)[: settings.retrieval_k * 2]

    return {
        "documents": docs,
        "retrieval_attempts": attempt + 1,
        "query_history": (state.get("query_history") or []) + queries,
        "_trace": {
            "attempt": attempt + 1,
            "queries": queries,
            "data_source": data_source,
            "retrieved": [
                {"title": d["title"], "source_type": d["source_type"], "score": d["score"]}
                for d in docs
            ],
        },
    }


@traced("grade_documents")
def grade_documents_node(state: AdvisorState) -> dict:
    docs = [dict(d) for d in state.get("documents", [])]
    question = state["effective_question"]
    missing = ""
    method = "llm"

    if docs:
        listing = "\n\n".join(
            f"Document {i}:\n{d['content'][:700]}" for i, d in enumerate(docs)
        )
        try:
            result = structured_call(
                DocGrades,
                prompts.GRADER_SYSTEM,
                prompts.GRADER_USER.format(question=question, documents=listing),
                fast=True,
            )
            by_index = {g.index: g for g in result.grades}
            for i, d in enumerate(docs):
                g = by_index.get(i)
                d["relevant"] = bool(g and g.relevant)
                d["grade_score"] = round(g.score, 3) if g else 0.0
                d["grade_reason"] = g.reason if g else "not graded"
            missing = result.missing_information
        except Exception:  # noqa: BLE001
            method = "similarity-threshold fallback"
            for d in docs:
                d["relevant"] = d["score"] >= 0.35
                d["grade_score"] = d["score"]
                d["grade_reason"] = "vector similarity fallback"
    else:
        missing = "No documents were retrieved."

    newly_relevant = [d for d in docs if d.get("relevant")]
    accumulated = dedupe((state.get("relevant_documents") or []) + newly_relevant)[:8]

    feedback = missing or (
        "" if newly_relevant else "Retrieved documents did not address the question."
    )

    return {
        "documents": docs,
        "relevant_documents": accumulated,
        "retrieval_feedback": feedback,
        "_trace": {
            "method": method,
            "graded": len(docs),
            "relevant_this_round": len(newly_relevant),
            "relevant_total": len(accumulated),
            "missing_information": feedback,
            "grades": [
                {"title": d["title"], "relevant": d.get("relevant"), "score": d.get("grade_score")}
                for d in docs
            ],
        },
    }


@traced("rewrite_query")
def rewrite_query_node(state: AdvisorState) -> dict:
    question = state["effective_question"]
    feedback = state.get("eval_feedback") or state.get("retrieval_feedback") or ""
    previous = state.get("query_history") or [question]
    try:
        result = structured_call(
            RewrittenQuery,
            prompts.REWRITE_SYSTEM,
            prompts.REWRITE_USER.format(
                question=question,
                previous_queries="\n".join(f"- {q}" for q in previous),
                feedback=feedback or "(not specified)",
            ),
            fast=True,
        )
        new_query, reasoning = result.query.strip(), result.reasoning
    except Exception:  # noqa: BLE001
        new_query, reasoning = f"{question} {feedback}".strip(), "fallback: appended feedback"

    return {
        "search_query": new_query,
        "_trace": {"old_query": previous[-1], "new_query": new_query, "reasoning": reasoning},
    }


# --------------------------------------------------------------------------- #
# Generation + evaluation loop
# --------------------------------------------------------------------------- #
@traced("generate")
def generate_node(state: AdvisorState) -> dict:
    docs = _context_docs(state)
    attempts = state.get("generation_attempts", 0)

    feedback_parts = []
    if state.get("review_decision") == "reject" and state.get("reviewer_feedback"):
        feedback_parts.append(f"Human reviewer: {state['reviewer_feedback']}")
    if attempts > 0 and state.get("eval_feedback"):
        feedback_parts.append(f"Automatic evaluator: {state['eval_feedback']}")

    revision_block = ""
    if feedback_parts and state.get("generation"):
        revision_block = prompts.REVISION_BLOCK.format(
            previous_answer=state["generation"], feedback="\n".join(feedback_parts)
        )

    answer = text_call(
        prompts.GENERATE_SYSTEM,
        prompts.GENERATE_USER.format(
            history=_history_text(state),
            question=state["effective_question"],
            context=_format_context(docs),
            revision_block=revision_block,
        ),
        fast=False,
    )

    return {
        "generation": answer,
        "generation_attempts": attempts + 1,
        "_trace": {
            "attempt": attempts + 1,
            "context_docs": len(docs),
            "revision": bool(revision_block),
            "feedback_used": feedback_parts,
        },
    }


@traced("evaluate_answer")
def evaluate_answer_node(state: AdvisorState) -> dict:
    docs = _context_docs(state)
    try:
        result = structured_call(
            AnswerEvaluation,
            prompts.EVALUATOR_SYSTEM,
            prompts.EVALUATOR_USER.format(
                question=state["effective_question"],
                context=_format_context(docs),
                answer=state.get("generation", ""),
            ),
            fast=False,
        )
        evaluation = result.model_dump()
        passed = (
            result.groundedness >= settings.groundedness_threshold
            and result.answer_relevance >= settings.relevance_threshold
        )
        feedback_lines = []
        if result.unsupported_claims:
            feedback_lines.append(
                "Remove or support these claims: " + "; ".join(result.unsupported_claims)
            )
        if result.missing_aspects:
            feedback_lines.append("Also cover: " + "; ".join(result.missing_aspects))
        if result.feedback:
            feedback_lines.append(result.feedback)
        feedback = "\n".join(feedback_lines)
    except Exception as exc:  # noqa: BLE001
        evaluation = {
            "groundedness": None,
            "answer_relevance": None,
            "unsupported_claims": [],
            "missing_aspects": [],
            "feedback": "",
            "error": f"Evaluator failed: {type(exc).__name__}",
        }
        passed = False
        feedback = ""

    return {
        "evaluation": evaluation,
        "quality_passed": passed,
        "eval_feedback": feedback,
        "_trace": {
            "groundedness": evaluation.get("groundedness"),
            "answer_relevance": evaluation.get("answer_relevance"),
            "passed": passed,
            "thresholds": {
                "groundedness": settings.groundedness_threshold,
                "relevance": settings.relevance_threshold,
            },
            "feedback": feedback,
            "error": evaluation.get("error"),
        },
    }


@traced("human_review")
def human_review_node(state: AdvisorState) -> dict:
    """HITL #2 — reviewer approval before final delivery."""
    response = interrupt(
        {
            "type": "answer_review",
            "question": state.get("question", ""),
            "answer": state.get("generation", ""),
            "evaluation": state.get("evaluation", {}),
            "quality_passed": state.get("quality_passed", False),
            "sources": _source_summary(_context_docs(state)),
            "retrieval_attempts": state.get("retrieval_attempts", 0),
            "generation_attempts": state.get("generation_attempts", 0),
            "reason": (
                "Review mode is 'always'."
                if state.get("review_mode") == "always"
                else "Automatic quality checks did not pass or a previous answer was rejected."
            ),
        }
    )
    if isinstance(response, str):
        response = {"action": response}
    response = response or {}
    action = response.get("action", "approve")

    update: dict = {"review_decision": action}
    if action == "edit" and (response.get("edited_answer") or "").strip():
        update["generation"] = response["edited_answer"].strip()
    if action == "reject":
        update["reviewer_feedback"] = (response.get("feedback") or "Please improve the answer.").strip()
        update["review_rounds"] = state.get("review_rounds", 0) + 1

    update["_trace"] = {
        "hitl": "resumed",
        "decision": action,
        "feedback": response.get("feedback", ""),
    }
    return update


# --------------------------------------------------------------------------- #
# Sensitive action branch (plan changes)
# --------------------------------------------------------------------------- #
ACTION_FIELDS = {
    "update_monthly_savings_target": ("goal_plan", "monthly_savings_target", "Monthly savings target", "number"),
    "update_max_monthly_spending": ("goal_plan", "maximum_monthly_spending", "Maximum monthly spending", "number"),
    "update_target_amount": ("plan", "target_amount", "Target amount", "number"),
    "update_deadline": ("plan", "deadline", "Deadline", "date"),
    "update_monthly_income": ("plan", "monthly_income", "Monthly income", "number"),
}


def _load_current_values(plan_id: str) -> dict:
    from database.database import SessionLocal
    from database.repositories import GoalPlanRepository, PlanRepository

    db = SessionLocal()
    try:
        plan = PlanRepository.get_by_id(db, plan_id)
        if plan is None:
            return {}
        goal_plan = GoalPlanRepository.get_by_plan_id(db, plan_id)
        return {
            "goal": plan.goal,
            "target_amount": plan.target_amount,
            "deadline": plan.deadline.strftime("%Y-%m-%d") if plan.deadline else None,
            "monthly_income": plan.monthly_income,
            "monthly_savings_target": goal_plan.monthly_savings_target if goal_plan else None,
            "maximum_monthly_spending": goal_plan.maximum_monthly_spending if goal_plan else None,
        }
    finally:
        db.close()


def parse_action_value(kind: str, raw: str):
    raw = str(raw).strip()
    if kind == "number":
        cleaned = re.sub(r"[^\d.\-]", "", raw.replace(",", ""))
        value = float(cleaned)
        if value < 0:
            raise ValueError("Value must be positive.")
        return value
    if kind == "date":
        value = datetime.strptime(raw[:10], "%Y-%m-%d")
        if value.date() <= datetime.now().date():
            raise ValueError("Deadline must be in the future.")
        return value.strftime("%Y-%m-%d")
    raise ValueError(f"Unknown value kind {kind}")


@traced("propose_action")
def propose_action_node(state: AdvisorState) -> dict:
    plan_id = state.get("plan_id")
    if not plan_id:
        return {
            "pending_action": {"valid": False, "error": "No plan selected."},
            "generation": "Please select a plan first so I know which plan to update.",
            "_trace": {"valid": False, "error": "no plan selected"},
        }

    try:
        current = _load_current_values(plan_id)
    except Exception as exc:  # noqa: BLE001
        current = {}
        load_error = str(exc)
    else:
        load_error = "" if current else "Plan not found."

    if load_error:
        return {
            "pending_action": {"valid": False, "error": load_error},
            "generation": f"I couldn't load your plan: {load_error}",
            "_trace": {"valid": False, "error": load_error},
        }

    try:
        proposal = structured_call(
            ActionProposal,
            prompts.ACTION_SYSTEM,
            prompts.ACTION_USER.format(current_values=current, question=state["effective_question"]),
            fast=False,
        )
    except Exception as exc:  # noqa: BLE001
        proposal = ActionProposal(action_type="none", new_value="", rationale=str(exc))

    if proposal.action_type == "none" or proposal.action_type not in ACTION_FIELDS:
        msg = (
            "I couldn't identify a concrete change. Try for example: "
            "\"Set my monthly savings target to 1500\" or \"Move my deadline to 2027-06-30\"."
        )
        return {
            "pending_action": {"valid": False, "error": "unrecognised change"},
            "generation": msg,
            "_trace": {"valid": False, "proposal": proposal.model_dump()},
        }

    table, field, label, kind = ACTION_FIELDS[proposal.action_type]
    try:
        new_value = parse_action_value(kind, proposal.new_value)
        error = ""
    except (ValueError, TypeError) as exc:
        new_value, error = proposal.new_value, str(exc)

    action = {
        "valid": not error,
        "error": error,
        "plan_id": plan_id,
        "action_type": proposal.action_type,
        "table": table,
        "field": field,
        "label": label,
        "kind": kind,
        "current_value": current.get(field),
        "new_value": new_value,
        "rationale": proposal.rationale,
        "plan_goal": current.get("goal"),
        "approved": False,
    }
    update = {"pending_action": action, "_trace": {k: action[k] for k in ("action_type", "label", "current_value", "new_value", "valid")}}
    if error:
        update["generation"] = f"I can't apply that change: {error}"
    return update


@traced("approve_action")
def approve_action_node(state: AdvisorState) -> dict:
    """HITL #3 — explicit human approval before modifying stored data."""
    action = dict(state.get("pending_action") or {})
    response = interrupt({"type": "action_approval", "action": action})

    if isinstance(response, bool):
        response = {"approved": response}
    response = response or {}
    approved = bool(response.get("approved"))
    comment = response.get("comment", "")

    if approved and response.get("new_value") not in (None, ""):
        try:
            action["new_value"] = parse_action_value(action["kind"], response["new_value"])
        except (ValueError, TypeError) as exc:
            approved = False
            comment = f"Invalid override value: {exc}"

    action["approved"] = approved
    update: dict = {"pending_action": action}
    if not approved:
        update["generation"] = (
            "No changes were made to your plan." + (f" ({comment})" if comment else "")
        )
    update["_trace"] = {"hitl": "resumed", "approved": approved, "comment": comment}
    return update


@traced("apply_action")
def apply_action_node(state: AdvisorState) -> dict:
    from database.database import SessionLocal
    from database.repositories import GoalPlanRepository, PlanRepository
    from rag.user_data_indexer import safe_index_plan

    action = state["pending_action"]
    value = action["new_value"]
    if action["kind"] == "date":
        value = datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)

    db = SessionLocal()
    try:
        repo = GoalPlanRepository if action["table"] == "goal_plan" else PlanRepository
        updated = repo.update_fields(db, action["plan_id"], **{action["field"]: value})
        ok = updated is not None
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        ok, error = False, str(exc)
    else:
        error = "" if ok else "Record not found."
    finally:
        db.close()

    reindexed = safe_index_plan(action["plan_id"]) if ok else 0
    if ok:
        message = (
            f"Done. {action['label']} for \"{action.get('plan_goal', 'your plan')}\" changed "
            f"from {action['current_value']} to {action['new_value']}. "
            "Your plan data has been re-indexed, so future answers use the new value."
        )
    else:
        message = f"The change could not be applied: {error}"

    return {
        "action_result": {"success": ok, "error": error, "reindexed_docs": reindexed},
        "generation": message,
        "_trace": {"success": ok, "error": error, "reindexed_docs": reindexed},
    }


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #
@traced("finalize")
def finalize_node(state: AdvisorState) -> dict:
    answer = state.get("generation", "").strip()
    route = state.get("route")
    if route in ("knowledge_query", "personal_data_query", "hybrid_query") and not state.get(
        "quality_passed"
    ) and state.get("review_decision") not in ("approve", "edit"):
        answer += (
            "\n\n_Note: automatic quality checks could not fully verify this answer "
            "against the sources._"
        )
    return {
        "final_answer": answer,
        "status": "completed",
        "_trace": {"route": route, "review_decision": state.get("review_decision", "")},
    }
