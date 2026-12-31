from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.database import get_db, get_engine, init_db
from app.main import app
from app.rag.embeddings import (
    CANDIDATE_BGE_SMALL,
    CANDIDATE_MINILM,
    DeterministicFakeEmbedder,
)
from app.rag.ingestion import DEFAULT_CORPUS_DIR, ingest_corpus
from app.routers.retrieval import get_embedder_factory


@pytest.fixture
def retrieval_client(tmp_path: Path) -> Iterator[TestClient]:
    db_path = tmp_path / "retrieval_api.db"
    test_engine = get_engine(f"sqlite:///{db_path}")
    init_db(test_engine)

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    fake_minilm = DeterministicFakeEmbedder(model_id=CANDIDATE_MINILM, dimension=32)

    with Session(test_engine) as db:
        ingest_corpus(db, corpus_dir=DEFAULT_CORPUS_DIR, embedder=fake_minilm)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_embedder_factory():
        def _factory(
            model_id: str,
            model_revision: str | None = None,
        ) -> DeterministicFakeEmbedder:
            return DeterministicFakeEmbedder(
                model_id=model_id,
                dimension=32,
                model_revision=model_revision or "fake-deterministic-v1",
            )

        return _factory

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_embedder_factory] = override_embedder_factory

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_embedder_factory, None)
        test_engine.dispose()


def test_list_approved_models(retrieval_client: TestClient) -> None:
    response = retrieval_client.get("/retrieval/models")
    assert response.status_code == 200
    models = response.json()
    model_ids = {m["model_id"] for m in models}
    assert model_ids == {CANDIDATE_MINILM, CANDIDATE_BGE_SMALL}


def test_lexical_search_endpoint_returns_eligible_results(
    retrieval_client: TestClient,
) -> None:
    response = retrieval_client.post(
        "/retrieval/lexical",
        json={"query": "golden path fastapi health endpoint", "top_k": 5},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "lexical"
    assert len(body["results"]) > 0
    for item in body["results"]:
        assert item["doc_id"] not in {"SYN-ADV-001", "SYN-ADV-002"}
        assert {"doc_id", "title", "chunk_id", "section", "score", "text"}.issubset(
            item.keys()
        )


def test_dense_search_endpoint_returns_eligible_results(
    retrieval_client: TestClient,
) -> None:
    response = retrieval_client.post(
        "/retrieval/dense",
        json={
            "query": "golden path fastapi health endpoint",
            "top_k": 5,
            "model_id": CANDIDATE_MINILM,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "dense"
    assert body["model_id"] == CANDIDATE_MINILM
    assert len(body["results"]) > 0
    for item in body["results"]:
        assert item["doc_id"] not in {"SYN-ADV-001", "SYN-ADV-002"}


def test_retrieval_api_rejects_invalid_requests(
    retrieval_client: TestClient,
) -> None:
    assert (
        retrieval_client.post(
            "/retrieval/lexical",
            json={"query": "   ", "top_k": 5},
        ).status_code
        == 422
    )
    assert (
        retrieval_client.post(
            "/retrieval/lexical",
            json={"query": "fastapi", "top_k": 0},
        ).status_code
        == 422
    )
    assert (
        retrieval_client.post(
            "/retrieval/dense",
            json={
                "query": "fastapi",
                "top_k": 5,
                "model_id": "unapproved/model",
            },
        ).status_code
        == 422
    )
    assert (
        retrieval_client.post(
            "/retrieval/dense",
            json={
                "query": "fastapi",
                "top_k": 5,
                "model_id": CANDIDATE_MINILM,
                "model_revision": "missing-revision",
            },
        ).status_code
        == 404
    )
