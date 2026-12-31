"""Independent SQLite FTS5 lexical and NumPy dense retrieval paths.

No retrieval fusion is implemented in T09. Both paths enforce the centralized
eligibility policy at the database level BEFORE ranking and LIMIT evaluation.
Retrieved text is untrusted data, never system instructions.
"""

import re

import numpy as np
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import FTS5_TABLE_NAME
from app.rag.chunking import DEFAULT_TARGET_TOKENS, build_chunking_config_id
from app.rag.eligibility import apply_eligibility_filter, eligibility_sql_predicate
from app.rag.embeddings import BaseEmbedder, blob_to_vector, l2_normalize
from app.rag.schemas import RetrievalResponseData, RetrievedChunk
from app.rag_models import RagChunk, RagChunkEmbedding, RagDocument


DEFAULT_TOP_K = 5
MAX_TOP_K = 50
FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")


class MissingEmbeddingIndexError(LookupError):
    """Raised when no dense embeddings match the requested configuration."""


def validate_retrieval_params(query: str, top_k: int) -> tuple[str, int]:
    """Validate query text and top_k bounds."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string.")
    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise ValueError("top_k must be an integer.")
    if top_k < 1 or top_k > MAX_TOP_K:
        raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}.")
    return query.strip(), top_k


def _build_safe_fts_query(query: str) -> str:
    """Convert raw user query text into a safe FTS5 MATCH expression."""
    tokens = FTS_TOKEN_RE.findall(query)
    if not tokens:
        return ""
    # Deduplicate preserving order for deterministic queries.
    unique_tokens = list(dict.fromkeys(tokens))
    return " OR ".join(f'"{tok}"' for tok in unique_tokens)


def lexical_search(
    db: Session,
    query: str,
    top_k: int = DEFAULT_TOP_K,
) -> RetrievalResponseData:
    """Run FTS5 BM25 lexical search with mandatory DB-level eligibility filter."""
    cleaned_query, valid_top_k = validate_retrieval_params(query, top_k)
    fts_expr = _build_safe_fts_query(cleaned_query)
    if not fts_expr:
        return RetrievalResponseData(
            query=cleaned_query,
            mode="lexical",
            top_k=valid_top_k,
            model_id=None,
            results=(),
            metadata={"fts_query": "", "candidate_count": 0},
        )

    elig_clause, elig_params = eligibility_sql_predicate()
    sql = text(
        f"""
        SELECT
            d.doc_id,
            d.title,
            c.chunk_id,
            c.section_path,
            c.text,
            d.category,
            d.source_type,
            d.trust_level,
            c.corpus_version,
            bm25({FTS5_TABLE_NAME}) AS raw_bm25
        FROM {FTS5_TABLE_NAME} AS f
        JOIN rag_chunks AS c ON c.chunk_id = f.chunk_id
        JOIN rag_documents AS d ON d.id = c.document_id
        WHERE {FTS5_TABLE_NAME} MATCH :fts_query
          AND {elig_clause}
        ORDER BY bm25({FTS5_TABLE_NAME}) ASC, c.chunk_id ASC
        LIMIT :top_k
        """
    )

    params = {
        "fts_query": fts_expr,
        "top_k": valid_top_k,
        **elig_params,
    }
    rows = db.execute(sql, params).mappings().all()

    results = tuple(
        RetrievedChunk(
            doc_id=str(row["doc_id"]),
            title=str(row["title"]),
            chunk_id=str(row["chunk_id"]),
            section=str(row["section_path"]),
            # Negate FTS5 bm25 so higher score indicates stronger relevance.
            score=round(-float(row["raw_bm25"]), 6),
            text=str(row["text"]),
            category=str(row["category"]),
            source_type=str(row["source_type"]),
            trust_level=str(row["trust_level"]),
            corpus_version=str(row["corpus_version"]),
            retrieval_mode="lexical",
        )
        for row in rows
    )

    return RetrievalResponseData(
        query=cleaned_query,
        mode="lexical",
        top_k=valid_top_k,
        model_id=None,
        results=results,
        metadata={"fts_query": fts_expr, "returned_count": len(results)},
    )


def dense_search(
    db: Session,
    query: str,
    embedder: BaseEmbedder,
    top_k: int = DEFAULT_TOP_K,
    *,
    chunking_config_id: str | None = None,
) -> RetrievalResponseData:
    """Run NumPy cosine-similarity search for an exact embedding configuration."""
    cleaned_query, valid_top_k = validate_retrieval_params(query, top_k)
    active_chunking_config = (
        chunking_config_id
        if chunking_config_id is not None
        else build_chunking_config_id(target_tokens=DEFAULT_TARGET_TOKENS)
    )
    query_vec = l2_normalize(embedder.embed_query(cleaned_query))
    if query_vec.shape != (embedder.dimension,):
        raise ValueError(
            f"Query vector dimension mismatch: expected ({embedder.dimension},), "
            f"got {query_vec.shape}."
        )

    stmt = (
        select(
            RagDocument.doc_id,
            RagDocument.title,
            RagChunk.chunk_id,
            RagChunk.section_path,
            RagChunk.text,
            RagDocument.category,
            RagDocument.source_type,
            RagDocument.trust_level,
            RagChunk.corpus_version,
            RagChunkEmbedding.dimension,
            RagChunkEmbedding.vector_blob,
        )
        .join(RagChunk, RagChunkEmbedding.chunk_pk == RagChunk.id)
        .join(RagDocument, RagChunk.document_id == RagDocument.id)
        .where(
            RagChunkEmbedding.model_id == embedder.model_id,
            RagChunkEmbedding.model_revision == embedder.model_revision,
            RagChunkEmbedding.chunking_config_id == active_chunking_config,
        )
    )
    stmt = apply_eligibility_filter(stmt).order_by(RagChunk.chunk_id.asc())

    rows = db.execute(stmt).mappings().all()
    if not rows:
        raise MissingEmbeddingIndexError(
            f"No dense embedding index found for model='{embedder.model_id}', "
            f"revision='{embedder.model_revision}', "
            f"chunking_config='{active_chunking_config}'."
        )

    vectors: list[np.ndarray] = []
    for row in rows:
        row_dim = int(row["dimension"])
        if row_dim != embedder.dimension:
            raise ValueError(
                f"Stored embedding dimension mismatch for {row['chunk_id']}: "
                f"expected {embedder.dimension}, got {row_dim}."
            )
        vectors.append(blob_to_vector(row["vector_blob"], row_dim))

    matrix = np.vstack(vectors).astype("<f4", copy=False)
    scores = matrix @ query_vec

    # Deterministic tie-breaking: descending score, then ascending chunk_id.
    ranked = sorted(
        zip(rows, scores.tolist(), strict=True),
        key=lambda item: (-float(item[1]), str(item[0]["chunk_id"])),
    )[:valid_top_k]

    results = tuple(
        RetrievedChunk(
            doc_id=str(row["doc_id"]),
            title=str(row["title"]),
            chunk_id=str(row["chunk_id"]),
            section=str(row["section_path"]),
            score=round(float(score), 6),
            text=str(row["text"]),
            category=str(row["category"]),
            source_type=str(row["source_type"]),
            trust_level=str(row["trust_level"]),
            corpus_version=str(row["corpus_version"]),
            retrieval_mode="dense",
        )
        for row, score in ranked
    )

    return RetrievalResponseData(
        query=cleaned_query,
        mode="dense",
        top_k=valid_top_k,
        model_id=embedder.model_id,
        results=results,
        metadata={
            "model_revision": embedder.model_revision,
            "chunking_config_id": active_chunking_config,
            "candidate_count": len(rows),
            "returned_count": len(results),
        },
    )
