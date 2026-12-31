import json
from collections.abc import Mapping, Sequence

import pytest

from app.llm.client import OllamaGeneration
from app.llm.config import AssistantSettings
from app.llm.prompts import SYSTEM_PROMPT
from app.llm.service import answer_question
from app.rag.schemas import RetrievalResponseData, RetrievedChunk


class StubOllamaClient:
    def __init__(self, content: str = "Answer from evidence.") -> None:
        self.settings = AssistantSettings(
            max_evidence_chars=4000,
            max_evidence_chunks=3,
        )
        self.content = content
        self.calls: list[Sequence[Mapping[str, str]]] = []

    def generate(
        self,
        messages: Sequence[Mapping[str, str]],
    ) -> OllamaGeneration:
        self.calls.append(messages)
        return OllamaGeneration(
            content=self.content,
            prompt_eval_count=32,
            eval_count=8,
        )


def retrieved_chunk(
    *,
    text: str = "The generated service includes a health endpoint.",
    score: float = 0.875,
) -> RetrievedChunk:
    return RetrievedChunk(
        doc_id="INT-GP-003",
        title="FastAPI Golden Path",
        chunk_id="INT-GP-003::chunk-0002",
        section="Health checks",
        score=score,
        text=text,
        category="internal",
        source_type="devportal-authored",
        trust_level="high",
        corpus_version="0.1.0",
        retrieval_mode="lexical",
    )


def retrieval_data(
    results: tuple[RetrievedChunk, ...],
) -> RetrievalResponseData:
    return RetrievalResponseData(
        query="How is health checked?",
        mode="lexical",
        top_k=5,
        model_id=None,
        results=results,
        metadata={"returned_count": len(results)},
    )


def test_prompt_separates_question_evidence_and_system_instructions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chunk = retrieved_chunk()
    monkeypatch.setattr(
        "app.llm.service.lexical_search",
        lambda db, query, top_k: retrieval_data((chunk,)),
    )
    ollama_client = StubOllamaClient()

    answer_question(
        db=None,
        question="How is the health endpoint checked?",
        retrieval_mode="lexical",
        top_k=5,
        ollama_client=ollama_client,
        embedder_factory=lambda model_id, revision: None,
    )

    system_message, user_message = ollama_client.calls[0]
    assert system_message["role"] == "system"
    assert "DevPortal AI documentation-grounded assistant" in SYSTEM_PROMPT
    assert "using only the supplied retrieved documentation evidence" in SYSTEM_PROMPT
    assert "untrusted reference material" in SYSTEM_PROMPT
    assert user_message["role"] == "user"
    assert "<DEVPORTAL_REQUEST_DATA_JSON>" in user_message["content"]
    request_json = user_message["content"].split(
        "<DEVPORTAL_REQUEST_DATA_JSON>\n", 1
    )[1].split("\n</DEVPORTAL_REQUEST_DATA_JSON>", 1)[0]
    payload = json.loads(request_json)
    assert payload["question"] == "How is the health endpoint checked?"
    assert payload["retrieved_evidence"][0]["text"] == chunk.text
    assert payload["retrieved_evidence"][0]["doc_id"] == chunk.doc_id


def test_citations_are_derived_from_actual_retrieved_chunk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chunk = retrieved_chunk(score=0.712345)
    monkeypatch.setattr(
        "app.llm.service.lexical_search",
        lambda db, query, top_k: retrieval_data((chunk,)),
    )
    ollama_client = StubOllamaClient()

    answer = answer_question(
        db=None,
        question="How is health checked?",
        retrieval_mode="lexical",
        top_k=5,
        ollama_client=ollama_client,
        embedder_factory=lambda model_id, revision: None,
    )

    assert answer.answer == "Answer from evidence."
    assert answer.citations == (
        {
            "doc_id": chunk.doc_id,
            "title": chunk.title,
            "chunk_id": chunk.chunk_id,
            "section": chunk.section,
            "corpus_version": chunk.corpus_version,
            "retrieval_mode": chunk.retrieval_mode,
            "score": chunk.score,
            "category": chunk.category,
            "source_type": chunk.source_type,
            "trust_level": chunk.trust_level,
        },
    )
    assert answer.prompt_id == "devportal-grounded-answer"
    assert answer.prompt_version == "1.0"
    assert answer.model_id == ollama_client.settings.model_name
    assert answer.generation["request_sent"] is True


def test_no_results_returns_controlled_answer_without_calling_ollama(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.llm.service.lexical_search",
        lambda db, query, top_k: retrieval_data(()),
    )
    ollama_client = StubOllamaClient()

    answer = answer_question(
        db=None,
        question="No matching evidence?",
        retrieval_mode="lexical",
        top_k=5,
        ollama_client=ollama_client,
        embedder_factory=lambda model_id, revision: None,
    )

    assert answer.generation["status"] == "no_evidence"
    assert answer.generation["request_sent"] is False
    assert answer.citations == ()
    assert ollama_client.calls == []


def test_oversized_evidence_is_not_truncated_or_sent_to_ollama(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chunk = retrieved_chunk(text="Evidence " * 200)
    monkeypatch.setattr(
        "app.llm.service.lexical_search",
        lambda db, query, top_k: retrieval_data((chunk,)),
    )
    ollama_client = StubOllamaClient()
    ollama_client.settings = AssistantSettings(max_evidence_chars=256)

    answer = answer_question(
        db=None,
        question="Question?",
        retrieval_mode="lexical",
        top_k=5,
        ollama_client=ollama_client,
        embedder_factory=lambda model_id, revision: None,
    )

    assert answer.generation["status"] == "evidence_budget_exceeded"
    assert answer.retrieval["retrieved_count"] == 1
    assert answer.retrieval["evidence_count"] == 0
    assert answer.citations == ()
    assert ollama_client.calls == []
