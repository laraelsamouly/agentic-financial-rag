"""
Knowledge-base ingestion pipeline.

markdown files -> header-aware split -> size-based split -> embeddings -> Chroma

Usage (from the backend folder):
    python -m rag.ingestion            # (re)build the knowledge base
    python -m rag.ingestion --plans    # also index every plan in Postgres
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from core.config import settings
from rag.vectorstore import get_kb_store

HEADERS = [("#", "title"), ("##", "section")]


def load_markdown_documents(directory: str | Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(Path(directory).glob("*.md")):
        docs.append(
            Document(
                page_content=path.read_text(encoding="utf-8"),
                metadata={"source": path.name},
            )
        )
    return docs


def split_documents(docs: list[Document]) -> list[Document]:
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=HEADERS, strip_headers=False
    )
    size_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    chunks: list[Document] = []
    for doc in docs:
        for section in header_splitter.split_text(doc.page_content):
            section.metadata = {**doc.metadata, **section.metadata}
            chunks.extend(size_splitter.split_documents([section]))

    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = i
        chunk.metadata["doc_type"] = "knowledge_base"
        # Title is useful for display; make sure it always exists
        chunk.metadata.setdefault("title", chunk.metadata["source"])
        chunk.metadata.setdefault("section", "")
    return chunks


def _chunk_id(chunk: Document) -> str:
    digest = hashlib.sha1(
        (chunk.metadata["source"] + chunk.page_content).encode("utf-8")
    ).hexdigest()
    return f"kb-{digest}"


def ingest_knowledge_base(reset: bool = True) -> int:
    store = get_kb_store()

    if reset:
        existing = store.get()["ids"]
        if existing:
            store.delete(ids=existing)

    docs = load_markdown_documents(settings.knowledge_base_dir)
    chunks = split_documents(docs)
    if chunks:
        store.add_documents(chunks, ids=[_chunk_id(c) for c in chunks])
    return len(chunks)


def ensure_knowledge_base() -> int:
    """Build the knowledge base only if the collection is empty (used at startup)."""
    store = get_kb_store()
    count = len(store.get(limit=1)["ids"])
    if count == 0:
        return ingest_knowledge_base(reset=False)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest the knowledge base.")
    parser.add_argument(
        "--plans", action="store_true", help="Also index all user plans from Postgres."
    )
    args = parser.parse_args()

    n = ingest_knowledge_base(reset=True)
    print(f"Indexed {n} knowledge-base chunks into '{settings.kb_collection}'.")

    if args.plans:
        from rag.user_data_indexer import index_all_plans

        n_plans = index_all_plans()
        print(f"Indexed {n_plans} plans into '{settings.user_collection}'.")


if __name__ == "__main__":
    main()
