from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


class RagDocument(Base):
    """Stores metadata and eligibility state for one ingested corpus document."""

    __tablename__ = "rag_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    doc_id: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    trust_level: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    retrieved_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_verified_date: Mapped[str] = mapped_column(String(32), nullable=False)
    license: Mapped[str | None] = mapped_column(String(120), nullable=True)
    tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    corpus_version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_retrieval_eligible: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )
    eligibility_reason: Mapped[str] = mapped_column(String(255), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    chunks: Mapped[list["RagChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )


class RagChunk(Base):
    """Stores one heading-aware chunk belonging to an ingested document."""

    __tablename__ = "rag_chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_rag_chunk_doc_index",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chunk_id: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
        index=True,
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("rag_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doc_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    section_heading: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        default="",
    )
    section_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
        default="",
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    is_retrieval_eligible: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )
    corpus_version: Mapped[str] = mapped_column(String(32), nullable=False)

    document: Mapped["RagDocument"] = relationship(back_populates="chunks")
    embeddings: Mapped[list["RagChunkEmbedding"]] = relationship(
        back_populates="chunk",
        cascade="all, delete-orphan",
    )


class RagChunkEmbedding(Base):
    """Stores dense embedding vector bytes for one chunk and embedding config."""

    __tablename__ = "rag_chunk_embeddings"
    __table_args__ = (
        UniqueConstraint(
            "chunk_pk",
            "model_id",
            "model_revision",
            "chunking_config_id",
            name="uq_rag_embedding_identity",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chunk_pk: Mapped[int] = mapped_column(
        ForeignKey("rag_chunks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    model_revision: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        default="unspecified",
        index=True,
    )
    chunking_config_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="v1:target=400:regex_word_punct_v1",
        index=True,
    )
    dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    dtype: Mapped[str] = mapped_column(String(32), nullable=False, default="float32")
    normalized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    vector_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    chunk: Mapped["RagChunk"] = relationship(back_populates="embeddings")


class RagIngestionRun(Base):
    """Audit record for one corpus ingestion execution."""

    __tablename__ = "rag_ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    corpus_version: Mapped[str] = mapped_column(String(32), nullable=False)
    corpus_path: Mapped[str] = mapped_column(String(500), nullable=False)
    documents_seen: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    documents_ingested: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    documents_unchanged: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    documents_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunks_created: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    eligible_documents: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    excluded_documents: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
