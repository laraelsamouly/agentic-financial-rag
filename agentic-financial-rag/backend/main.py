"""
FastAPI entry point.

Run from the backend folder:
    uvicorn main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import database.models  # noqa: F401  (registers ORM models)
from api.advisor_routes import router as advisor_router
from api.plan_routes import router as plan_router
from core.config import settings
from database.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    # Build the vector knowledge base on first start (no-op if it already exists).
    try:
        from rag.ingestion import ensure_knowledge_base

        added = ensure_knowledge_base()
        if added:
            print(f"[startup] Indexed {added} knowledge-base chunks.")
    except Exception as exc:  # noqa: BLE001
        print(f"[startup] Knowledge base not ready: {exc}")

    yield


app = FastAPI(
    title="AI Financial Planner – Agentic RAG",
    description="Multi-agent financial planning + an Agentic RAG advisor built with LangChain & LangGraph.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(plan_router)
app.include_router(advisor_router)


@app.get("/")
def root():
    return {"message": "Backend Running!"}
