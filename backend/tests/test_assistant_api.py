from collections.abc import Iterator
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.database import get_db, get_engine, init_db
from app.llm.client import OllamaConnectionError, OllamaGeneration
from app.llm.config import AssistantSettings
from app.main import app
from app.rag.embeddings import (
    CANDIDATE_MINILM,
    DeterministicFakeEmbedder,
)
from app.rag.ingestion import DEFAULT_CORPUS_DIR, ingest_corpus
from app.routers.assistant import get_ollama_client
from app.routers.retrieval import get_embedder_factory


class StubOllamaClient:
    def __init__(self) -> None:
        self.settings = AssistantSettings()
        self.calls: list[list[dict[str, str]]] = []
        self.response_content: str | None = None

    def generate(
        self,
        messages: list[dict[str, str]],
    ) -> OllamaGeneration:
        self.calls.append(messages)
        content = self.response_content
        if content is None:
            request_json = messages[1]["content"].split(
                "<DEVPORTAL_REQUEST_DATA_JSON>\n", 1
            )[1].split("\n</DEVPORTAL_REQUEST_DATA_JSON>", 1)[0]
            evidence = json.loads(request_json)["retrieved_evidence"][0]
            content = json.dumps(
                {
                    "insufficient_evidence": False,
                    "claims": [
                        {
                            "text": (
                                "The evidence describes the health endpoint."
                            ),
                            "citations": [evidence["chunk_id"]],
                            "supporting_quotes": [
                                {
                                    "chunk_id": evidence["chunk_id"],
                                    "quote": evidence["text"][:80].strip(),
                                }
                            ],
                        }
                    ],
                }
            )
        return OllamaGeneration(
            content=content,
            prompt_eval_count=20,
            eval_count=9,
        )


@pytest.fixture
def assistant_client(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, StubOllamaClient, list[tuple[str, str | None]]]]:
    db_path = tmp_path / "assistant_api.db"
    test_engine = get_engine(f"sqlite:///{db_path}")
    init_db(test_engine)
    session_local = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    fake_minilm = DeterministicFakeEmbedder(
        model_id=CANDIDATE_MINILM,
        dimension=32,
    )
    with Session(test_engine) as db:
        report = ingest_corpus(
            db,
            corpus_dir=DEFAULT_CORPUS_DIR,
            embedder=fake_minilm,
        )
    assert report.status == "completed"

    embedder_calls: list[tuple[str, str | None]] = []
    ollama_client = StubOllamaClient()

    def override_get_db() -> Iterator[Session]:
        db = session_local()
        try:
            yield db
        finally:
            db.close()

    def override_embedder_factory():
        def factory(
            model_id: str,
            model_revision: str | None = None,
        ) -> DeterministicFakeEmbedder:
            embedder_calls.append((model_id, model_revision))
            return DeterministicFakeEmbedder(
                model_id=model_id,
                dimension=32,
                model_revision=model_revision or "fake-deterministic-v1",
            )

        return factory

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_embedder_factory] = override_embedder_factory
    app.dependency_overrides[get_ollama_client] = lambda: ollama_client

    try:
        yield TestClient(app), ollama_client, embedder_calls
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_embedder_factory, None)
        app.dependency_overrides.pop(get_ollama_client, None)
        test_engine.dispose()


def test_lexical_assistant_path_returns_structured_citations_and_existing_routes(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
) -> None:
    client, ollama_client, embedder_calls = assistant_client

    response = client.post(
        "/assistant/answer",
        json={
            "question": "How does the FastAPI golden path provide a health endpoint?",
            "retrieval_mode": "lexical",
            "top_k": 5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "The evidence describes the health endpoint."
    assert body["retrieval"]["retrieval_mode"] == "lexical"
    assert body["retrieval"]["retrieved_count"] > 0
    assert body["retrieval"]["evidence_count"] > 0
    assert body["citations"]
    assert {
        "doc_id",
        "title",
        "chunk_id",
        "section",
        "corpus_version",
        "retrieval_mode",
    }.issubset(body["citations"][0])
    assert body["citations"][0]["doc_id"] != "SYN-ADV-001"
    assert body["prompt_id"] == "devportal-grounded-answer"
    assert body["model_id"] == "llama3.2:3b"
    assert ollama_client.calls
    assert embedder_calls == []

    assert client.get("/health").status_code == 200
    assert client.get("/services").status_code == 200
    assert client.get("/retrieval/models").status_code == 200


def test_dense_assistant_path_uses_injected_fake_embedder(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
) -> None:
    client, ollama_client, embedder_calls = assistant_client

    response = client.post(
        "/assistant/answer",
        json={
            "question": "How does the FastAPI golden path provide a health endpoint?",
            "retrieval_mode": "dense",
            "top_k": 5,
            "model_id": CANDIDATE_MINILM,
            "model_revision": "fake-deterministic-v1",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["retrieval"]["retrieval_mode"] == "dense"
    assert body["retrieval"]["retrieval_model_id"] == CANDIDATE_MINILM
    assert body["retrieval"]["retrieval_model_revision"] == (
        "fake-deterministic-v1"
    )
    assert body["citations"]
    assert embedder_calls == [(CANDIDATE_MINILM, "fake-deterministic-v1")]
    assert ollama_client.calls


def test_no_retrieval_results_do_not_call_ollama(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
) -> None:
    client, ollama_client, _ = assistant_client

    response = client.post(
        "/assistant/answer",
        json={
            "question": "qzxvnonexistenttoken",
            "retrieval_mode": "lexical",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["generation"]["status"] == "no_evidence"
    assert body["generation"]["request_sent"] is False
    assert body["citations"] == []
    assert ollama_client.calls == []


@pytest.mark.parametrize(
    ("model_output", "expected_status"),
    [
        (
            json.dumps(
                {
                    "insufficient_evidence": False,
                    "claims": [
                        {
                            "text": "An unsupported generated claim.",
                            "citations": ["SYN-FAKE-001::chunk-0001"],
                            "supporting_quotes": [
                                {
                                    "chunk_id": "SYN-FAKE-001::chunk-0001",
                                    "quote": "An unsupported generated claim.",
                                }
                            ],
                        }
                    ],
                }
            ),
            "citation_validation_failed",
        ),
        (
            json.dumps(
                {
                    "insufficient_evidence": False,
                    "claims": [
                        {
                            "text": "A claim without citations.",
                            "citations": [],
                            "supporting_quotes": [],
                        }
                    ],
                }
            ),
            "citation_validation_failed",
        ),
    ],
)
def test_invalid_model_citations_are_not_returned_by_api(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
    model_output: str,
    expected_status: str,
) -> None:
    client, ollama_client, _ = assistant_client
    ollama_client.response_content = model_output

    response = client.post(
        "/assistant/answer",
        json={
            "question": "How does the FastAPI golden path provide a health endpoint?",
            "retrieval_mode": "lexical",
            "top_k": 5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["generation"]["status"] == expected_status
    assert body["citations"] == []
    assert "cannot be presented as a grounded answer" in body["answer"]


def test_model_insufficient_evidence_response_is_refused_by_api(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
) -> None:
    client, ollama_client, _ = assistant_client
    ollama_client.response_content = json.dumps(
        {"insufficient_evidence": True, "claims": []}
    )

    response = client.post(
        "/assistant/answer",
        json={
            "question": "How does the FastAPI golden path provide a health endpoint?",
            "retrieval_mode": "lexical",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["generation"]["status"] == "refused"
    assert body["citations"] == []
    assert "does not provide sufficient evidence" in body["answer"]


def test_ollama_failure_maps_to_service_unavailable(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
) -> None:
    client, _, _ = assistant_client

    class FailingOllamaClient(StubOllamaClient):
        def generate(self, messages: list[dict[str, str]]) -> OllamaGeneration:
            raise OllamaConnectionError("private connection detail")

    app.dependency_overrides[get_ollama_client] = FailingOllamaClient
    try:
        response = client.post(
            "/assistant/answer",
            json={"question": "How is the service health checked?"},
        )
    finally:
        app.dependency_overrides.pop(get_ollama_client, None)

    assert response.status_code == 503
    assert response.json()["detail"] == "The local assistant model is unavailable."
    assert "private connection detail" not in response.text


@pytest.mark.parametrize(
    "payload",
    [
        {"question": "   "},
        {"question": "valid question", "retrieval_mode": "hybrid"},
        {"question": "valid question", "top_k": 0},
        {"question": "valid question", "top_k": 51},
        {
            "question": "valid question",
            "retrieval_mode": "dense",
            "model_id": "unapproved/model",
        },
    ],
)
def test_assistant_request_validation(
    assistant_client: tuple[
        TestClient,
        StubOllamaClient,
        list[tuple[str, str | None]],
    ],
    payload: dict[str, Any],
) -> None:
    client, ollama_client, _ = assistant_client

    response = client.post("/assistant/answer", json=payload)

    assert response.status_code == 422
    assert ollama_client.calls == []
