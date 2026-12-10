"""
Embedding model + Chroma vector store factories.

Two collections are used:
* `finance_knowledge`    – curated personal-finance knowledge base (markdown docs)
* `user_financial_data`  – each user's plan, analyses, goal plan and weekly reports
                           (metadata `plan_id` is used to scope retrieval)
"""

from __future__ import annotations

from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

from core.config import settings


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    provider = settings.embedding_provider.lower()

    if provider == "huggingface":
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            encode_kwargs={"normalize_embeddings": True},
        )

    if provider == "fastembed":
        from langchain_community.embeddings import FastEmbedEmbeddings

        return FastEmbedEmbeddings(model_name=settings.embedding_model)

    raise ValueError(
        f"Unsupported EMBEDDING_PROVIDER '{settings.embedding_provider}'. "
        "Use 'huggingface' or 'fastembed'."
    )


@lru_cache(maxsize=4)
def get_vectorstore(collection_name: str) -> Chroma:
    return Chroma(
        collection_name=collection_name,
        embedding_function=get_embeddings(),
        persist_directory=settings.vector_store_dir,
        # cosine distance -> relevance score in [0, 1]
        collection_metadata={"hnsw:space": "cosine"},
    )


def get_kb_store() -> Chroma:
    return get_vectorstore(settings.kb_collection)


def get_user_store() -> Chroma:
    return get_vectorstore(settings.user_collection)
