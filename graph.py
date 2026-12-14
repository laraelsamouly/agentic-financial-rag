"""
LangGraph workflow for the Agentic RAG financial advisor.

                         ┌────────────── clarify (HITL) ◄──┐
                         ▼                                  │
START ─► router ──┬─► general_chat ─────────────────────────┼──► finalize ─► END
                  ├─► out_of_scope ─────────────────────────┤
                  ├─► propose_action ─► approve_action (HITL) ─► apply_action ─┤
                  ├─► decompose ─► retrieve                 │
                  └─► retrieve ─► grade_documents ─┬─► rewrite_query ─► retrieve (loop)
                                                   └─► generate ─► evaluate_answer
                                    evaluate_answer ─┬─► generate (regenerate loop)
                                                     ├─► rewrite_query (re-retrieve loop)
                                                     ├─► human_review (HITL) ─┬─► generate
                                                     │                         └─► finalize
                                                     └─► finalize
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from agentic import edges, nodes
from agentic.state import AdvisorState
from core.config import settings


def build_checkpointer():
    """SQLite checkpointer (survives restarts) with an in-memory fallback."""
    if settings.checkpointer.lower() == "sqlite":
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver

            conn = sqlite3.connect(settings.checkpoint_db_path, check_same_thread=False)
            saver = SqliteSaver(conn)
            saver.setup()
            return saver
        except ImportError:
            print("[graph] langgraph-checkpoint-sqlite not installed; using in-memory checkpointer.")

    from langgraph.checkpoint.memory import InMemorySaver

    return InMemorySaver()


def build_graph(checkpointer=None):
    builder = StateGraph(AdvisorState)

    # ----- nodes -----
    builder.add_node("router", nodes.router_node)
    builder.add_node("clarify", nodes.clarify_node)
    builder.add_node("general_chat", nodes.general_chat_node)
    builder.add_node("out_of_scope", nodes.out_of_scope_node)
    builder.add_node("decompose", nodes.decompose_node)
    builder.add_node("retrieve", nodes.retrieve_node)
    builder.add_node("grade_documents", nodes.grade_documents_node)
    builder.add_node("rewrite_query", nodes.rewrite_query_node)
    builder.add_node("generate", nodes.generate_node)
    builder.add_node("evaluate_answer", nodes.evaluate_answer_node)
    builder.add_node("human_review", nodes.human_review_node)
    builder.add_node("propose_action", nodes.propose_action_node)
    builder.add_node("approve_action", nodes.approve_action_node)
    builder.add_node("apply_action", nodes.apply_action_node)
    builder.add_node("finalize", nodes.finalize_node)

    # ----- edges -----
    builder.add_edge(START, "router")

    builder.add_conditional_edges(
        "router",
        edges.route_after_router,
        {
            "clarify": "clarify",
            "general_chat": "general_chat",
            "out_of_scope": "out_of_scope",
            "propose_action": "propose_action",
            "decompose": "decompose",
            "retrieve": "retrieve",
        },
    )
    builder.add_edge("clarify", "router")          # re-route with the clarified question

    builder.add_edge("general_chat", "finalize")
    builder.add_edge("out_of_scope", "finalize")

    builder.add_edge("decompose", "retrieve")
    builder.add_edge("retrieve", "grade_documents")
    builder.add_conditional_edges(
        "grade_documents",
        edges.route_after_grading,
        {"generate": "generate", "rewrite_query": "rewrite_query"},
    )
    builder.add_edge("rewrite_query", "retrieve")  # self-correction loop #1

    builder.add_edge("generate", "evaluate_answer")
    builder.add_conditional_edges(
        "evaluate_answer",
        edges.route_after_evaluation,
        {
            "generate": "generate",            # self-correction loop #2 (regenerate)
            "rewrite_query": "rewrite_query",  # self-correction loop #3 (re-retrieve)
            "human_review": "human_review",
            "finalize": "finalize",
        },
    )
    builder.add_conditional_edges(
        "human_review",
        edges.route_after_review,
        {"generate": "generate", "finalize": "finalize"},
    )

    builder.add_conditional_edges(
        "propose_action",
        edges.route_after_proposal,
        {"approve_action": "approve_action", "finalize": "finalize"},
    )
    builder.add_conditional_edges(
        "approve_action",
        edges.route_after_action_review,
        {"apply_action": "apply_action", "finalize": "finalize"},
    )
    builder.add_edge("apply_action", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=checkpointer)


@lru_cache(maxsize=1)
def get_advisor_graph():
    return build_graph(checkpointer=build_checkpointer())


def get_mermaid() -> str:
    """Mermaid source of the compiled graph (used by README / report / UI)."""
    return build_graph().get_graph().draw_mermaid()


if __name__ == "__main__":
    print(get_mermaid())
