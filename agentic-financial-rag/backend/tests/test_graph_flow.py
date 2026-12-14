"""
End-to-end graph tests with a fake LLM and fake retriever (no network, no DB).

They exercise: conditional routing, the retrieval self-correction loop,
the evaluation loop, and HITL interrupt / resume with a checkpointer.
"""

import uuid

import pytest

pytest.importorskip("langgraph")
pytest.importorskip("langchain_chroma")

from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402

from agentic import nodes  # noqa: E402
from agentic.graph import build_graph  # noqa: E402
from agentic.schemas import (  # noqa: E402
    AnswerEvaluation,
    DocGrade,
    DocGrades,
    RewrittenQuery,
    RouteDecision,
    SubQueries,
)
from agentic.state import initial_state  # noqa: E402


class FakeLLM:
    def __init__(self, route="knowledge_query", grade_plan=None, eval_plan=None):
        self.route = route
        self.grade_plan = list(grade_plan or [True])   # relevance per grading round
        self.eval_plan = list(eval_plan or [(0.95, 0.95)])

    def structured(self, schema, system, user, fast=True):
        if schema is RouteDecision:
            source = nodes.ROUTE_TO_SOURCE[self.route]
            return RouteDecision(
                route=self.route, data_source=source, complexity="simple",
                needs_clarification=False, clarification_question="", reasoning="test",
            )
        if schema is SubQueries:
            return SubQueries(queries=["q1", "q2"])
        if schema is DocGrades:
            relevant = self.grade_plan.pop(0) if self.grade_plan else True
            return DocGrades(
                grades=[DocGrade(index=0, relevant=relevant, score=0.9 if relevant else 0.1)],
                missing_information="" if relevant else "budget rule details",
            )
        if schema is RewrittenQuery:
            return RewrittenQuery(query="refined query", reasoning="test")
        if schema is AnswerEvaluation:
            g, r = self.eval_plan.pop(0) if self.eval_plan else (0.95, 0.95)
            return AnswerEvaluation(groundedness=g, answer_relevance=r, feedback="fix it")
        raise AssertionError(f"unexpected schema {schema}")

    def text(self, system, user, fast=False):
        return "Use the 50/30/20 rule [S1]."


def fake_docs(query, *args, **kwargs):
    return [{
        "content": "The 50/30/20 rule splits income into needs, wants and savings.",
        "source": "01_budgeting_frameworks.md", "title": "Budgeting Frameworks",
        "section": "", "doc_type": "knowledge_base", "source_type": "knowledge_base",
        "score": 0.8, "query": query,
    }]


@pytest.fixture
def run(monkeypatch):
    def _run(llm: FakeLLM, question="What is the 50/30/20 rule?", plan_id=None, review_mode="auto"):
        monkeypatch.setattr(nodes, "structured_call", llm.structured)
        monkeypatch.setattr(nodes, "text_call", llm.text)
        monkeypatch.setattr(nodes, "search_knowledge_base", fake_docs)
        monkeypatch.setattr(nodes, "search_user_data", fake_docs)
        monkeypatch.setattr(nodes, "_list_plans", lambda: [{"id": "p1", "goal": "Car"}])
        graph = build_graph(InMemorySaver())
        config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 60}
        graph.invoke(initial_state(question, plan_id, review_mode), config)
        return graph, config

    return _run


def visited(graph, config):
    return [t["node"] for t in graph.get_state(config).values["trace"]]


def interrupts(graph, config):
    snap = graph.get_state(config)
    return [i.value for t in snap.tasks for i in t.interrupts]


def test_knowledge_query_happy_path(run):
    graph, config = run(FakeLLM())
    path = visited(graph, config)
    assert path == ["router", "retrieve", "grade_documents", "generate", "evaluate_answer", "finalize"]
    assert graph.get_state(config).values["status"] == "completed"


def test_out_of_scope_skips_retrieval(run):
    graph, config = run(FakeLLM(route="out_of_scope"), question="Write me a poem")
    assert visited(graph, config) == ["router", "out_of_scope", "finalize"]


def test_retrieval_self_correction_loop(run):
    graph, config = run(FakeLLM(grade_plan=[False, True]))
    path = visited(graph, config)
    assert path.count("retrieve") == 2
    assert "rewrite_query" in path


def test_generation_self_correction_loop(run):
    graph, config = run(FakeLLM(eval_plan=[(0.2, 0.9), (0.95, 0.95)]))
    path = visited(graph, config)
    assert path.count("generate") == 2


def test_hitl_review_approve(run):
    graph, config = run(FakeLLM(), review_mode="always")
    pending = interrupts(graph, config)
    assert pending and pending[0]["type"] == "answer_review"

    graph.invoke(Command(resume={"action": "approve"}), config)
    assert interrupts(graph, config) == []
    assert graph.get_state(config).values["status"] == "completed"


def test_hitl_review_edit(run):
    graph, config = run(FakeLLM(), review_mode="always")
    graph.invoke(Command(resume={"action": "edit", "edited_answer": "Edited."}), config)
    assert graph.get_state(config).values["final_answer"].startswith("Edited.")


def test_personal_query_without_plan_asks_for_clarification(run):
    graph, config = run(FakeLLM(route="personal_data_query"), question="How much did I spend on food?")
    pending = interrupts(graph, config)
    assert pending and pending[0]["type"] == "clarification" and pending[0]["needs_plan"]

    graph.invoke(Command(resume={"answer": "", "plan_id": "p1"}), config)
    values = graph.get_state(config).values
    assert values["plan_id"] == "p1"
    assert values["status"] == "completed"
    assert visited(graph, config)[:4] == ["router", "clarify", "router", "retrieve"]
