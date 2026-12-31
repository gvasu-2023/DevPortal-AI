"""Grounded assistant orchestration over the existing T09 retrieval paths."""

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
import json
import time

from sqlalchemy.orm import Session

from app.rag.chunking import DEFAULT_TARGET_TOKENS, build_chunking_config_id
from app.rag.embeddings import (
    DEFAULT_EMBEDDING_MODEL,
    BaseEmbedder,
    validate_model_id,
)
from app.rag.retrieval import dense_search, lexical_search
from app.rag.schemas import RetrievalResponseData, RetrievedChunk
from app.llm.client import OllamaClient
from app.llm.prompts import PROMPT_ID, PROMPT_VERSION, build_messages


NO_EVIDENCE_ANSWER = (
    "No eligible documentation evidence was retrieved, so I cannot provide "
    "a grounded answer."
)
EVIDENCE_BUDGET_ANSWER = (
    "The retrieved evidence exceeded the configured prompt budget, so I cannot "
    "provide a grounded answer."
)


@dataclass(frozen=True)
class EvidenceItem:
    """Complete retrieved chunk metadata and text passed to the model."""

    doc_id: str
    title: str
    chunk_id: str
    section: str
    text: str
    score: float
    category: str
    source_type: str
    trust_level: str
    corpus_version: str
    retrieval_mode: str

    @classmethod
    def from_result(cls, result: RetrievedChunk) -> "EvidenceItem":
        return cls(
            doc_id=result.doc_id,
            title=result.title,
            chunk_id=result.chunk_id,
            section=result.section,
            text=result.text,
            score=result.score,
            category=result.category,
            source_type=result.source_type,
            trust_level=result.trust_level,
            corpus_version=result.corpus_version,
            retrieval_mode=result.retrieval_mode,
        )

    def citation(self) -> dict[str, object]:
        """Return application-authored citation metadata from this result."""
        return {
            "doc_id": self.doc_id,
            "title": self.title,
            "chunk_id": self.chunk_id,
            "section": self.section,
            "corpus_version": self.corpus_version,
            "retrieval_mode": self.retrieval_mode,
            "score": self.score,
            "category": self.category,
            "source_type": self.source_type,
            "trust_level": self.trust_level,
        }


@dataclass(frozen=True)
class AssistantAnswer:
    """Structured assistant result before FastAPI response validation."""

    answer: str
    citations: tuple[dict[str, object], ...]
    retrieval: dict[str, object]
    model_id: str
    prompt_id: str
    prompt_version: str
    generation: dict[str, object]


def answer_question(
    *,
    db: Session,
    question: str,
    retrieval_mode: str,
    top_k: int,
    ollama_client: OllamaClient,
    embedder_factory: Callable[[str, str | None], BaseEmbedder],
    model_id: str | None = None,
    model_revision: str | None = None,
    target_tokens: int = DEFAULT_TARGET_TOKENS,
) -> AssistantAnswer:
    """Retrieve actual T09 evidence, bound it, and generate a grounded answer."""
    if retrieval_mode == "lexical":
        retrieval = lexical_search(db, query=question, top_k=top_k)
    elif retrieval_mode == "dense":
        model_spec = validate_model_id(model_id or DEFAULT_EMBEDDING_MODEL)
        chunking_config_id = build_chunking_config_id(
            target_tokens=target_tokens
        )
        embedder = embedder_factory(model_spec.model_id, model_revision)
        retrieval = dense_search(
            db,
            query=question,
            embedder=embedder,
            top_k=top_k,
            chunking_config_id=chunking_config_id,
        )
    else:
        raise ValueError("retrieval_mode must be 'lexical' or 'dense'.")

    evidence = _bounded_evidence(
        retrieval.results,
        max_chunks=ollama_client.settings.max_evidence_chunks,
        max_chars=ollama_client.settings.max_evidence_chars,
    )
    retrieval_metadata = _retrieval_metadata(
        retrieval,
        top_k=top_k,
        evidence_count=len(evidence),
    )
    generation_metadata: dict[str, object] = {
        "status": "generated",
        "request_sent": False,
        "elapsed_ms": None,
        "prompt_eval_count": None,
        "eval_count": None,
        "options": ollama_client.settings.generation_options,
    }

    if not retrieval.results:
        generation_metadata["status"] = "no_evidence"
        return _assistant_answer(
            NO_EVIDENCE_ANSWER,
            (),
            retrieval_metadata,
            ollama_client,
            generation_metadata,
        )

    if not evidence:
        generation_metadata["status"] = "evidence_budget_exceeded"
        return _assistant_answer(
            EVIDENCE_BUDGET_ANSWER,
            (),
            retrieval_metadata,
            ollama_client,
            generation_metadata,
        )

    messages = build_messages(
        question,
        [asdict(item) for item in evidence],
    )
    started_at = time.perf_counter()
    generated = ollama_client.generate(messages)
    elapsed_ms = (time.perf_counter() - started_at) * 1000.0
    generation_metadata.update(
        {
            "request_sent": True,
            "elapsed_ms": round(elapsed_ms, 3),
            "prompt_eval_count": generated.prompt_eval_count,
            "eval_count": generated.eval_count,
        }
    )
    return _assistant_answer(
        generated.content,
        tuple(item.citation() for item in evidence),
        retrieval_metadata,
        ollama_client,
        generation_metadata,
    )


def _bounded_evidence(
    results: tuple[RetrievedChunk, ...],
    *,
    max_chunks: int,
    max_chars: int,
) -> tuple[EvidenceItem, ...]:
    """Take a ranked prefix that fits without truncating evidence metadata."""
    selected: list[EvidenceItem] = []
    for result in results[:max_chunks]:
        candidate = [*selected, EvidenceItem.from_result(result)]
        serialized = json.dumps(
            [asdict(item) for item in candidate],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if len(serialized) > max_chars:
            break
        selected.append(candidate[-1])
    return tuple(selected)


def _retrieval_metadata(
    retrieval: RetrievalResponseData,
    *,
    top_k: int,
    evidence_count: int,
) -> dict[str, object]:
    metadata: dict[str, object] = {
        "retrieval_mode": retrieval.mode,
        "top_k": top_k,
        "retrieved_count": len(retrieval.results),
        "evidence_count": evidence_count,
        "retrieval_model_id": retrieval.model_id,
        "retrieval_model_revision": retrieval.metadata.get("model_revision"),
        "chunking_config_id": retrieval.metadata.get("chunking_config_id"),
        "candidate_count": retrieval.metadata.get("candidate_count"),
    }
    return metadata


def _assistant_answer(
    answer: str,
    citations: tuple[dict[str, object], ...],
    retrieval: Mapping[str, object],
    ollama_client: OllamaClient,
    generation: Mapping[str, object],
) -> AssistantAnswer:
    return AssistantAnswer(
        answer=answer,
        citations=citations,
        retrieval=dict(retrieval),
        model_id=ollama_client.settings.model_name,
        prompt_id=PROMPT_ID,
        prompt_version=PROMPT_VERSION,
        generation=dict(generation),
    )
