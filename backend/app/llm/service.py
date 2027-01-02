"""Grounded assistant orchestration over the existing T09 retrieval paths."""

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
import json
import re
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
INSUFFICIENT_EVIDENCE_ANSWER = (
    "The retrieved documentation does not provide sufficient evidence to answer "
    "that question."
)
INVALID_MODEL_OUTPUT_ANSWER = (
    "The generated response did not follow the required evidence format, so it "
    "cannot be presented as a grounded answer."
)
INVALID_CITATION_ANSWER = (
    "The generated response could not be verified against the supplied evidence, "
    "so it cannot be presented as a grounded answer."
)
CITATION_CHUNK_ID_PATTERN = re.compile(
    r"[A-Z0-9][A-Z0-9-]*::chunk-[0-9]{4,}\Z",
    flags=re.ASCII,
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


@dataclass(frozen=True)
class _ValidatedModelAnswer:
    answer: str
    citation_chunk_ids: tuple[str, ...]
    status: str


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
    """Retrieve actual T09 evidence and validate the model's structured output.

    An empty retrieval is handled deterministically. Relevance and semantic
    claim support remain model-dependent; no keyword-based relevance heuristic
    is applied.
    """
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
    validated = _validate_model_output(generated.content, evidence)
    generation_metadata.update(
        {
            "request_sent": True,
            "elapsed_ms": round(elapsed_ms, 3),
            "prompt_eval_count": generated.prompt_eval_count,
            "eval_count": generated.eval_count,
            "status": validated.status,
        }
    )
    evidence_by_chunk_id = {item.chunk_id: item for item in evidence}
    return _assistant_answer(
        validated.answer,
        tuple(
            evidence_by_chunk_id[chunk_id].citation()
            for chunk_id in validated.citation_chunk_ids
        ),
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


def _validate_model_output(
    content: str,
    evidence: tuple[EvidenceItem, ...],
) -> _ValidatedModelAnswer:
    """Validate structured claims, exact evidence references, and quote spans.

    This verifies citation identity and quote membership only; it does not prove
    that a claim is semantically entailed by its cited text.
    """
    try:
        body = json.loads(content, object_pairs_hook=_reject_duplicate_json_keys)
    except (TypeError, ValueError):
        return _invalid_model_output()

    if (
        not isinstance(body, dict)
        or set(body) != {"insufficient_evidence", "claims"}
        or not isinstance(body.get("claims"), list)
        or type(body.get("insufficient_evidence")) is not bool
    ):
        return _invalid_model_output()

    if body["insufficient_evidence"]:
        return _ValidatedModelAnswer(
            answer=INSUFFICIENT_EVIDENCE_ANSWER,
            citation_chunk_ids=(),
            status="refused",
        )

    claims = body["claims"]
    if not claims:
        return _invalid_model_output()

    evidence_by_id = {item.chunk_id: item for item in evidence}
    answer_claims: list[str] = []
    cited_ids: list[str] = []

    for claim in claims:
        if (
            not isinstance(claim, dict)
            or set(claim) != {"text", "citations", "supporting_quotes"}
            or not isinstance(claim.get("text"), str)
            or not claim["text"].strip()
        ):
            return _invalid_model_output()

        references = claim["citations"]
        quotes = claim["supporting_quotes"]
        if not isinstance(references, list) or not references:
            return _invalid_citation_output()
        if not isinstance(quotes, list) or not quotes:
            return _invalid_citation_output()

        claim_reference_ids: list[str] = []
        for reference in references:
            if (
                not isinstance(reference, str)
                or CITATION_CHUNK_ID_PATTERN.fullmatch(reference) is None
                or reference not in evidence_by_id
            ):
                return _invalid_citation_output()
            if reference not in claim_reference_ids:
                claim_reference_ids.append(reference)

        quoted_reference_ids: set[str] = set()
        for quote_record in quotes:
            if (
                not isinstance(quote_record, dict)
                or set(quote_record) != {"chunk_id", "quote"}
                or not isinstance(quote_record.get("chunk_id"), str)
                or not isinstance(quote_record.get("quote"), str)
            ):
                return _invalid_citation_output()

            chunk_id = quote_record["chunk_id"]
            quote = " ".join(quote_record["quote"].split())
            source = evidence_by_id.get(chunk_id)
            if (
                chunk_id not in claim_reference_ids
                or source is None
                or not quote
                or quote not in " ".join(source.text.split())
            ):
                return _invalid_citation_output()
            quoted_reference_ids.add(chunk_id)

        if not set(claim_reference_ids).issubset(quoted_reference_ids):
            return _invalid_citation_output()

        answer_claims.append(claim["text"].strip())
        for chunk_id in claim_reference_ids:
            if chunk_id not in cited_ids:
                cited_ids.append(chunk_id)

    return _ValidatedModelAnswer(
        answer="\n".join(answer_claims),
        citation_chunk_ids=tuple(cited_ids),
        status="generated",
    )


def _reject_duplicate_json_keys(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _invalid_model_output() -> _ValidatedModelAnswer:
    return _ValidatedModelAnswer(
        answer=INVALID_MODEL_OUTPUT_ANSWER,
        citation_chunk_ids=(),
        status="invalid_model_output",
    )


def _invalid_citation_output() -> _ValidatedModelAnswer:
    return _ValidatedModelAnswer(
        answer=INVALID_CITATION_ANSWER,
        citation_chunk_ids=(),
        status="citation_validation_failed",
    )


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
