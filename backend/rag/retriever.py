"""
Retrieval helpers that return plain, JSON-serialisable dicts
(so they can live inside the checkpointed LangGraph state).
"""

from __future__ import annotations

from core.config import settings
from rag.vectorstore import get_kb_store, get_user_store


def _to_dict(doc, score: float, source_type: str, query: str) -> dict:
    meta = doc.metadata or {}
    return {
        "content": doc.page_content,
        "source": meta.get("source", "unknown"),
        "title": meta.get("title") or meta.get("source", "unknown"),
        "section": meta.get("section", ""),
        "doc_type": meta.get("doc_type", source_type),
        "source_type": source_type,  # knowledge_base | user_data
        "score": round(float(score), 4),
        "query": query,
    }


def search_knowledge_base(query: str, k: int | None = None) -> list[dict]:
    store = get_kb_store()
    results = store.similarity_search_with_relevance_scores(query, k=k or settings.retrieval_k)
    return [_to_dict(d, s, "knowledge_base", query) for d, s in results]


def search_user_data(query: str, plan_id: str, k: int | None = None) -> list[dict]:
    if not plan_id:
        return []
    store = get_user_store()
    results = store.similarity_search_with_relevance_scores(
        query, k=k or settings.retrieval_k, filter={"plan_id": str(plan_id)}
    )
    return [_to_dict(d, s, "user_data", query) for d, s in results]


def dedupe(docs: list[dict]) -> list[dict]:
    """Keep the best-scoring copy of each chunk."""
    best: dict[str, dict] = {}
    for doc in docs:
        key = doc["source"] + "::" + doc["content"][:80]
        if key not in best or doc["score"] > best[key]["score"]:
            best[key] = doc
    return sorted(best.values(), key=lambda d: -d["score"])
