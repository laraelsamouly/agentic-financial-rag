"""
Central configuration for the backend.

Every tunable value is read from environment variables (see `.env.example`)
so that the graph, the RAG layer and the API can be configured without
touching code.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Settings:
    # ---------- LLM ----------
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    # Large model: answer generation + planning agents
    llm_model: str = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    # Fast model: routing, grading, query rewriting, evaluation
    fast_llm_model: str = os.getenv("FAST_LLM_MODEL", "openai/gpt-oss-20b")
    llm_temperature: float = _env_float("LLM_TEMPERATURE", 0.2)

    # ---------- Embeddings / vector store ----------
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "huggingface")
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    vector_store_dir: str = os.getenv(
        "VECTOR_STORE_DIR", str(BACKEND_DIR / "vector_store")
    )
    knowledge_base_dir: str = os.getenv(
        "KNOWLEDGE_BASE_DIR", str(BACKEND_DIR / "rag" / "knowledge_base")
    )
    kb_collection: str = os.getenv("KB_COLLECTION", "finance_knowledge")
    user_collection: str = os.getenv("USER_COLLECTION", "user_financial_data")
    chunk_size: int = _env_int("CHUNK_SIZE", 800)
    chunk_overlap: int = _env_int("CHUNK_OVERLAP", 120)
    retrieval_k: int = _env_int("RETRIEVAL_K", 4)

    # ---------- Self-correction loop ----------
    max_retrieval_retries: int = _env_int("MAX_RETRIEVAL_RETRIES", 2)
    max_generation_retries: int = _env_int("MAX_GENERATION_RETRIES", 2)
    max_clarifications: int = _env_int("MAX_CLARIFICATIONS", 2)
    min_relevant_docs: int = _env_int("MIN_RELEVANT_DOCS", 1)
    groundedness_threshold: float = _env_float("GROUNDEDNESS_THRESHOLD", 0.7)
    relevance_threshold: float = _env_float("RELEVANCE_THRESHOLD", 0.7)

    # ---------- Human in the loop ----------
    # always | auto | off   (auto = only when quality checks failed)
    default_review_mode: str = os.getenv("DEFAULT_REVIEW_MODE", "auto")

    # ---------- Checkpointing ----------
    checkpointer: str = os.getenv("CHECKPOINTER", "sqlite")  # sqlite | memory
    checkpoint_db_path: str = os.getenv(
        "CHECKPOINT_DB_PATH", str(BACKEND_DIR / "checkpoints.sqlite")
    )

    # ---------- App ----------
    default_user_id: str = os.getenv(
        "DEFAULT_USER_ID", "506016a2-2283-4c35-8bbe-8debe5b7c365"
    )
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv(
                "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",")
            if o.strip()
        ]
    )
    upload_dir: str = os.getenv("UPLOAD_DIR", str(BACKEND_DIR / "uploads"))


settings = Settings()
