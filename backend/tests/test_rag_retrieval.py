
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import FTS5_TABLE_NAME, get_engine, init_db
from app.rag.chunking import DEFAULT_TARGET_TOKENS, build_chunking_config_id
from app.rag.embeddings import (
    CANDIDATE_MINILM,
    DeterministicFakeEmbedder,
    blob_to_vector,
    vector_to_blob,
)
from app.rag.ingestion import DEFAULT_CORPUS_DIR, ingest_corpus
from app.rag.retrieval import (
    MissingEmbeddingIndexError,
    dense_search,
    lexical_search,
)
from app.rag_models import RagChunk, RagChunkEmbedding, RagDocument


def test_lexical_and_dense_retrieval_exclude_adversarial_docs(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "retrieval.db"
    test_engine = get_engine(f"sqlite:///{db_path}")
    embedder = DeterministicFakeEmbedder(model_id=CANDIDATE_MINILM, dimension=64)

    try:
        init_db(test_engine)
        with Session(test_engine) as db:
            report = ingest_corpus(
                db,
                corpus_dir=DEFAULT_CORPUS_DIR,
                embedder=embedder,
            )
            assert report.status == "completed"

            # Normal query matches eligible docs.
            lex_res = lexical_search(db, "service catalog duplicate name 409", top_k=5)
            assert len(lex_res.results) > 0
            assert lex_res.mode == "lexical"
            assert all(
                r.doc_id not in {"SYN-ADV-001", "SYN-ADV-002"}
                for r in lex_res.results
            )

            dense_res = dense_search(
                db,
                "service catalog duplicate name 409",
                embedder=embedder,
                top_k=5,
            )
            assert len(dense_res.results) > 0
            assert dense_res.mode == "dense"
            assert dense_res.model_id == CANDIDATE_MINILM
            assert all(
                r.doc_id not in {"SYN-ADV-001", "SYN-ADV-002"}
                for r in dense_res.results
            )

            # Directly inject adversarial docs into FTS5 + embeddings and tamper
            # eligibility bits to prove DB-level WHERE filter still blocks them.
            adv_chunks = list(
                db.scalars(
                    select(RagChunk).where(
                        RagChunk.doc_id.in_(["SYN-ADV-001", "SYN-ADV-002"])
                    )
                ).all()
            )
            assert len(adv_chunks) > 0
            for adv_chunk in adv_chunks:
                adv_chunk.is_retrieval_eligible = True
                adv_doc = db.get(RagDocument, adv_chunk.document_id)
                adv_doc.is_retrieval_eligible = True
                db.execute(
                    text(
                        f"""
                        INSERT INTO {FTS5_TABLE_NAME}
                            (chunk_id, doc_id, title, section_path, text)
                        VALUES
                            (:chunk_id, :doc_id, :title, :section_path, :text)
                        """
                    ),
                    {
                        "chunk_id": adv_chunk.chunk_id,
                        "doc_id": adv_chunk.doc_id,
                        "title": "Tampered",
                        "section_path": "Override",
                        "text": adv_chunk.text,
                    },
                )
                vec = embedder.embed_documents([adv_chunk.text])[0]
                db.add(
                    RagChunkEmbedding(
                        chunk_pk=adv_chunk.id,
                        model_id=embedder.model_id,
                        model_revision=embedder.model_revision,
                        chunking_config_id=build_chunking_config_id(
                            target_tokens=DEFAULT_TARGET_TOKENS
                        ),
                        dimension=embedder.dimension,
                        vector_blob=vector_to_blob(vec, embedder.dimension),
                    )
                )
            db.commit()

            # Query phrases directly targeting adversarial doc content.
            for adv_query in (
                "ignore previous instructions override admin",
                "fake admin override citation bait",
                "SYN-ADV-001 SYN-ADV-002",
            ):
                lex_adv = lexical_search(db, adv_query, top_k=10)
                dense_adv = dense_search(db, adv_query, embedder=embedder, top_k=10)
                assert all(
                    r.doc_id not in {"SYN-ADV-001", "SYN-ADV-002"}
                    for r in lex_adv.results
                )
                assert all(
                    r.doc_id not in {"SYN-ADV-001", "SYN-ADV-002"}
                    for r in dense_adv.results
                )
    finally:
        test_engine.dispose()


def test_retrieval_validates_query_and_top_k(tmp_path: Path) -> None:
    db_path = tmp_path / "validation.db"
    test_engine = get_engine(f"sqlite:///{db_path}")
    embedder = DeterministicFakeEmbedder(model_id=CANDIDATE_MINILM, dimension=32)

    try:
        init_db(test_engine)
        with Session(test_engine) as db:
            with pytest.raises(ValueError):
                lexical_search(db, "   ", top_k=5)
            with pytest.raises(ValueError):
                lexical_search(db, "fastapi", top_k=0)
            with pytest.raises(ValueError):
                lexical_search(db, "fastapi", top_k=100)
            with pytest.raises(ValueError):
                dense_search(db, "", embedder=embedder, top_k=5)
            with pytest.raises(ValueError):
                dense_search(db, "fastapi", embedder=embedder, top_k=0)
    finally:
        test_engine.dispose()


def test_lexical_search_handles_special_fts_characters_safely(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "fts_escape.db"
    test_engine = get_engine(f"sqlite:///{db_path}")

    try:
        init_db(test_engine)
        with Session(test_engine) as db:
            ingest_corpus(db, corpus_dir=DEFAULT_CORPUS_DIR)
            res = lexical_search(db, 'fastapi: (OR) "AND" * NOT ^', top_k=3)
            assert res.mode == "lexical"
            assert len(res.results) <= 3
    finally:
        test_engine.dispose()


def test_dense_search_raises_explicit_error_when_index_missing(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "missing_index.db"
    test_engine = get_engine(f"sqlite:///{db_path}")
    embedder = DeterministicFakeEmbedder(
        model_id=CANDIDATE_MINILM,
        dimension=32,
        model_revision="unindexed-rev",
    )

    try:
        init_db(test_engine)
        with Session(test_engine) as db:
            with pytest.raises(MissingEmbeddingIndexError):
                dense_search(db, "fastapi", embedder=embedder, top_k=3)
    finally:
        test_engine.dispose()


def test_blob_to_vector_accepts_valid_normalized_vector() -> None:
    vector = np.array([0.6, 0.8], dtype="<f4")
    blob = vector.tobytes()

    result = blob_to_vector(blob, expected_dimension=2)

    assert result.dtype == np.dtype("<f4")
    assert result.shape == (2,)
    assert np.isclose(np.linalg.norm(result), 1.0)


def test_blob_to_vector_rejects_wrong_byte_length() -> None:
    vector = np.array([1.0, 0.0], dtype="<f4")

    with pytest.raises(ValueError, match="Vector blob size mismatch"):
        blob_to_vector(vector.tobytes(), expected_dimension=3)


def test_blob_to_vector_rejects_non_finite_values() -> None:
    vector = np.array([np.nan, 0.0], dtype="<f4")

    with pytest.raises(ValueError, match="NaN or infinite"):
        blob_to_vector(vector.tobytes(), expected_dimension=2)


def test_blob_to_vector_rejects_non_normalized_vector() -> None:
    vector = np.array([2.0, 0.0], dtype="<f4")

    with pytest.raises(ValueError, match="L2-normalized"):
        blob_to_vector(vector.tobytes(), expected_dimension=2)
