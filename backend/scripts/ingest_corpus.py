#!/usr/bin/env python3
"""CLI script to ingest the frozen T08 corpus into the DevPortal AI database."""

import argparse
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.rag.chunking import DEFAULT_TARGET_TOKENS  # noqa: E402
from app.rag.embeddings import (  # noqa: E402
    DEFAULT_EMBEDDING_MODEL,
    SentenceTransformerEmbedder,
)
from app.rag.ingestion import DEFAULT_CORPUS_DIR, ingest_corpus  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=DEFAULT_CORPUS_DIR,
        help="Path to frozen docs/corpus directory.",
    )
    parser.add_argument(
        "--target-tokens",
        type=int,
        default=DEFAULT_TARGET_TOKENS,
        help="Approximate token target per chunk.",
    )
    parser.add_argument(
        "--with-embeddings",
        action="store_true",
        help="Generate dense embeddings for eligible chunks (CPU).",
    )
    parser.add_argument(
        "--model-id",
        type=str,
        default=DEFAULT_EMBEDDING_MODEL,
        help="Approved embedding model ID (used with --with-embeddings).",
    )
    parser.add_argument(
        "--model-revision",
        type=str,
        default=None,
        help="Optional pinned HuggingFace model revision.",
    )
    args = parser.parse_args()

    init_db()
    embedder = (
        SentenceTransformerEmbedder(
            model_id=args.model_id,
            model_revision=args.model_revision,
        )
        if args.with_embeddings
        else None
    )

    with SessionLocal() as db:
        report = ingest_corpus(
            db,
            corpus_dir=args.corpus_dir,
            embedder=embedder,
            target_tokens=args.target_tokens,
        )

    print(f"Status: {report.status}")
    print(f"Corpus version: {report.corpus_version}")
    print(f"Documents seen: {report.documents_seen}")
    print(f"Ingested: {report.documents_ingested}")
    print(f"Unchanged: {report.documents_unchanged}")
    print(f"Failed: {report.documents_failed}")
    print(f"Chunks created: {report.chunks_created}")
    print(f"Eligible documents: {report.eligible_documents}")
    print(f"Excluded documents: {report.excluded_documents}")

    return 0 if report.documents_failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
