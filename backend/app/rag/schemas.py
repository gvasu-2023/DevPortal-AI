from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class EligibilityDecision:
    """Result of applying the centralized retrieval-eligibility policy."""

    eligible: bool
    reason: str


@dataclass(frozen=True)
class ChunkDraft:
    """Intermediate representation of a Markdown chunk prior to persistence."""

    chunk_index: int
    section_heading: str
    section_path: str
    text: str
    token_count: int
    chunk_hash: str
    oversized_atomic: bool = False


@dataclass(frozen=True)
class DocumentIngestionOutcome:
    """Outcome for one document during corpus ingestion."""

    doc_id: str
    status: str  # "ingested", "unchanged", "failed"
    eligible: bool | None = None
    eligibility_reason: str | None = None
    chunk_count: int = 0
    error: str | None = None


@dataclass(frozen=True)
class IngestionReport:
    """Summary of one corpus ingestion execution."""

    corpus_version: str
    corpus_path: str
    status: str  # "completed", "partial", "failed"
    documents_seen: int
    documents_ingested: int
    documents_unchanged: int
    documents_failed: int
    chunks_created: int
    eligible_documents: int
    excluded_documents: int
    outcomes: tuple[DocumentIngestionOutcome, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class RetrievedChunk:
    """One ranked chunk returned by lexical or dense retrieval."""

    doc_id: str
    title: str
    chunk_id: str
    section: str
    score: float
    text: str
    category: str
    source_type: str
    trust_level: str
    corpus_version: str
    retrieval_mode: str


@dataclass(frozen=True)
class RetrievalResponseData:
    """Structured retrieval result returned by the retrieval layer."""

    query: str
    mode: str
    top_k: int
    model_id: str | None
    results: tuple[RetrievedChunk, ...]
    metadata: dict[str, Any] = field(default_factory=dict)
