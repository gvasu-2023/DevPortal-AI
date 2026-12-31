"""Idempotent, transactional snapshot ingestion of the frozen T08 corpus.

Reads ``docs/corpus/manifest.yaml`` and each Markdown document without
modifying any corpus or manifest file. Performs full manifest and document
preflight validation BEFORE any database writes so the previous valid snapshot
is preserved intact if validation or ingestion fails.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from sqlalchemy import select, text
from sqlalchemy.orm import Session
import yaml

from app.database import FTS5_TABLE_NAME
from app.rag.chunking import (
    DEFAULT_TARGET_TOKENS,
    build_chunking_config_id,
    chunk_markdown,
)
from app.rag.eligibility import evaluate_retrieval_eligibility
from app.rag.embeddings import BaseEmbedder, vector_to_blob
from app.rag.schemas import (
    ChunkDraft,
    DocumentIngestionOutcome,
    EligibilityDecision,
    IngestionReport,
)
from app.rag_models import (
    RagChunk,
    RagChunkEmbedding,
    RagDocument,
    RagIngestionRun,
)


DEFAULT_CORPUS_DIR = Path(__file__).resolve().parents[3] / "docs" / "corpus"
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", flags=re.S)
CONTENT_HASH_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class _ValidatedCorpusDoc:
    doc_id: str
    title: str
    category: str
    source_type: str
    rel_path: str
    content_hash: str
    trust_level: str
    status: str
    source_url: str | None
    source_version: str | None
    retrieved_date: str | None
    last_verified_date: str
    license: str | None
    tags_json: str
    decision: EligibilityDecision
    chunk_drafts: tuple[ChunkDraft, ...]


def parse_frontmatter(raw_text: str, source_label: str) -> tuple[dict, str]:
    """Parse YAML frontmatter and Markdown body from a corpus document."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    match = FRONTMATTER_RE.match(normalized)
    if not match:
        raise ValueError(f"{source_label}: missing or malformed YAML frontmatter.")

    front_raw, body = match.group(1), match.group(2)
    metadata = yaml.safe_load(front_raw)
    if not isinstance(metadata, dict):
        raise ValueError(f"{source_label}: frontmatter did not parse to a mapping.")
    return metadata, body


def digest_body(body: str) -> str:
    """Compute SHA-256 hex digest of UTF-8 LF-normalized Markdown body."""
    normalized = body.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def compute_manifest_hash(manifest_path: Path) -> str:
    """Compute SHA-256 hex digest of LF-normalized manifest.yaml."""
    normalized = (
        manifest_path.read_text(encoding="utf-8")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _preflight_validate_corpus(
    corpus_dir: Path,
    target_tokens: int,
) -> tuple[str, str, list[_ValidatedCorpusDoc]]:
    """Validate manifest and every document before any database mutation."""
    resolved_root = corpus_dir.resolve()
    manifest_path = resolved_root / "manifest.yaml"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Corpus manifest not found: {manifest_path}")

    manifest_hash = compute_manifest_hash(manifest_path)
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Corpus manifest must be a YAML mapping.")

    corpus_version = str(manifest.get("corpus_version") or "").strip()
    if not corpus_version:
        raise ValueError("Corpus manifest is missing 'corpus_version'.")

    corpus_status = str(manifest.get("corpus_status") or "").strip().lower()
    if corpus_status != "frozen":
        raise ValueError(
            f"Corpus status must be 'frozen' for ingestion, got '{corpus_status}'."
        )

    entries = manifest.get("documents")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Corpus manifest 'documents' must be a non-empty list.")

    seen_doc_ids: set[str] = set()
    seen_paths: set[str] = set()
    validated_docs: list[_ValidatedCorpusDoc] = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"Manifest entry at index {index} must be a mapping.")

        doc_id = str(entry.get("doc_id") or "").strip()
        rel_path = str(entry.get("path") or "").strip()
        if not doc_id or not rel_path:
            raise ValueError(
                f"Manifest entry at index {index} is missing doc_id or path."
            )

        if doc_id in seen_doc_ids:
            raise ValueError(f"Duplicate doc_id in manifest: '{doc_id}'.")
        seen_doc_ids.add(doc_id)

        norm_rel_path = rel_path.replace("\\", "/")
        if norm_rel_path in seen_paths:
            raise ValueError(f"Duplicate document path in manifest: '{rel_path}'.")
        seen_paths.add(norm_rel_path)

        doc_path = (resolved_root / rel_path).resolve()
        if not doc_path.is_relative_to(resolved_root) or not doc_path.is_file():
            raise ValueError(f"{doc_id}: missing or unsafe document path '{rel_path}'.")

        if not doc_path.name.startswith(doc_id):
            raise ValueError(
                f"{doc_id}: filename '{doc_path.name}' must start with doc_id."
            )

        raw_text = doc_path.read_text(encoding="utf-8")
        metadata, body = parse_frontmatter(raw_text, rel_path)

        front_doc_id = str(metadata.get("doc_id") or "").strip()
        if front_doc_id != doc_id:
            raise ValueError(
                f"doc_id mismatch: manifest='{doc_id}', frontmatter='{front_doc_id}'."
            )

        declared_hash = str(metadata.get("content_hash") or "").strip()
        if not CONTENT_HASH_RE.fullmatch(declared_hash):
            raise ValueError(f"{doc_id}: invalid or missing content_hash.")

        actual_hash = digest_body(body)
        if actual_hash != declared_hash:
            raise ValueError(
                f"{doc_id}: content_hash mismatch "
                f"(declared={declared_hash[:12]}..., actual={actual_hash[:12]}...)."
            )

        manifest_category = str(entry.get("category") or "").strip()
        front_category = str(metadata.get("category") or "").strip()
        if manifest_category and front_category and manifest_category != front_category:
            raise ValueError(
                f"{doc_id}: category mismatch between manifest and frontmatter."
            )
        category = front_category or manifest_category

        manifest_source_type = str(entry.get("source_type") or "").strip()
        front_source_type = str(metadata.get("source_type") or "").strip()
        if (
            manifest_source_type
            and front_source_type
            and manifest_source_type != front_source_type
        ):
            raise ValueError(
                f"{doc_id}: source_type mismatch between manifest and frontmatter."
            )
        source_type = front_source_type or manifest_source_type

        manifest_status = str(entry.get("status") or "").strip()
        front_status = str(metadata.get("status") or "").strip()
        if manifest_status and front_status and manifest_status != front_status:
            raise ValueError(
                f"{doc_id}: status mismatch between manifest and frontmatter."
            )
        status = front_status or manifest_status

        title = str(metadata.get("title") or entry.get("title") or "").strip()
        if not title:
            raise ValueError(f"{doc_id}: missing title.")

        trust_level = str(metadata.get("trust_level") or "").strip()
        last_verified_date = str(metadata.get("last_verified_date") or "").strip()
        if not trust_level or not last_verified_date:
            raise ValueError(
                f"{doc_id}: missing trust_level or last_verified_date."
            )

        tags = metadata.get("tags")
        tags_list = tags if isinstance(tags, list) else []

        decision = evaluate_retrieval_eligibility(
            doc_id=doc_id,
            category=category,
            source_type=source_type,
            status=status,
            trust_level=trust_level,
        )

        chunk_drafts = chunk_markdown(body, target_tokens=target_tokens)
        if not chunk_drafts:
            raise ValueError(f"{doc_id}: produced zero chunks.")

        validated_docs.append(
            _ValidatedCorpusDoc(
                doc_id=doc_id,
                title=title,
                category=category,
                source_type=source_type,
                rel_path=norm_rel_path,
                content_hash=actual_hash,
                trust_level=trust_level,
                status=status,
                source_url=(
                    str(metadata["source_url"]).strip()
                    if metadata.get("source_url") is not None
                    else None
                ),
                source_version=(
                    str(metadata["source_version"]).strip()
                    if metadata.get("source_version") is not None
                    else None
                ),
                retrieved_date=(
                    str(metadata["retrieved_date"]).strip()
                    if metadata.get("retrieved_date") is not None
                    else None
                ),
                last_verified_date=last_verified_date,
                license=(
                    str(metadata["license"]).strip()
                    if metadata.get("license") is not None
                    else None
                ),
                tags_json=json.dumps(tags_list),
                decision=decision,
                chunk_drafts=tuple(chunk_drafts),
            )
        )

    return corpus_version, manifest_hash, validated_docs


def _upsert_embeddings_for_chunks(
    db: Session,
    chunks: list[RagChunk],
    embedder: BaseEmbedder,
    chunking_config_id: str,
) -> None:
    """Generate and upsert dense embeddings keyed by full identity."""
    if not chunks:
        return

    existing_chunk_pks = {
        row[0]
        for row in db.execute(
            select(RagChunkEmbedding.chunk_pk).where(
                RagChunkEmbedding.model_id == embedder.model_id,
                RagChunkEmbedding.model_revision == embedder.model_revision,
                RagChunkEmbedding.chunking_config_id == chunking_config_id,
                RagChunkEmbedding.chunk_pk.in_([c.id for c in chunks]),
            )
        ).all()
    }
    missing = [c for c in chunks if c.id not in existing_chunk_pks]
    if not missing:
        return

    vectors = embedder.embed_documents([c.text for c in missing])
    for chunk, vector in zip(missing, vectors, strict=True):
        db.add(
            RagChunkEmbedding(
                chunk_pk=chunk.id,
                model_id=embedder.model_id,
                model_revision=embedder.model_revision,
                chunking_config_id=chunking_config_id,
                dimension=embedder.dimension,
                dtype="float32",
                normalized=True,
                vector_blob=vector_to_blob(
                    vector,
                    embedder.dimension,
                    require_normalized=True,
                ),
            )
        )


def _delete_fts_for_doc(db: Session, doc_id: str) -> None:
    db.execute(
        text(f"DELETE FROM {FTS5_TABLE_NAME} WHERE doc_id = :doc_id"),
        {"doc_id": doc_id},
    )


def _insert_fts_for_chunks(
    db: Session,
    doc: RagDocument,
    chunks: list[RagChunk],
) -> None:
    if not doc.is_retrieval_eligible:
        return
    for chunk in chunks:
        if not chunk.is_retrieval_eligible:
            continue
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
                "chunk_id": chunk.chunk_id,
                "doc_id": doc.doc_id,
                "title": doc.title,
                "section_path": chunk.section_path,
                "text": chunk.text,
            },
        )


def ingest_corpus(
    db: Session,
    corpus_dir: Path = DEFAULT_CORPUS_DIR,
    *,
    embedder: BaseEmbedder | None = None,
    target_tokens: int = DEFAULT_TARGET_TOKENS,
) -> IngestionReport:
    """Atomically ingest a frozen corpus snapshot into SQLite, FTS5, and vectors.

    If preflight validation or any DB step fails, the previous valid snapshot
    is preserved untouched and a failed ``RagIngestionRun`` audit row is recorded.
    """
    resolved_root = corpus_dir.resolve()
    chunking_config_id = build_chunking_config_id(target_tokens=target_tokens)
    started_at = datetime.now(timezone.utc)

    # Phase A: Full preflight validation before touching any snapshot table.
    try:
        corpus_version, manifest_hash, validated_docs = _preflight_validate_corpus(
            resolved_root,
            target_tokens=target_tokens,
        )
    except Exception as exc:
        db.rollback()
        failed_run = RagIngestionRun(
            corpus_version="invalid",
            corpus_path=str(resolved_root),
            documents_seen=0,
            documents_failed=1,
            status="failed",
            details_json=json.dumps(
                {
                    "stage": "preflight",
                    "error": str(exc),
                    "chunking_config_id": chunking_config_id,
                }
            ),
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(failed_run)
        db.commit()
        return IngestionReport(
            corpus_version="invalid",
            corpus_path=str(resolved_root),
            status="failed",
            documents_seen=0,
            documents_ingested=0,
            documents_unchanged=0,
            documents_failed=1,
            chunks_created=0,
            eligible_documents=0,
            excluded_documents=0,
            outcomes=(
                DocumentIngestionOutcome(
                    doc_id="<manifest>",
                    status="failed",
                    error=str(exc),
                ),
            ),
        )

    # Phase B: Atomic full-snapshot reconciliation in a single transaction.
    outcomes: list[DocumentIngestionOutcome] = []
    ingested_count = 0
    unchanged_count = 0
    chunks_created_total = 0
    eligible_docs = 0
    excluded_docs = 0
    removed_doc_ids: list[str] = []

    try:
        existing_docs = {
            doc.doc_id: doc
            for doc in db.scalars(select(RagDocument)).all()
        }
        snapshot_doc_ids = {d.doc_id for d in validated_docs}

        # Reconcile removed documents so they cannot remain retrievable.
        for obsolete_doc_id in sorted(set(existing_docs) - snapshot_doc_ids):
            _delete_fts_for_doc(db, obsolete_doc_id)
            db.delete(existing_docs[obsolete_doc_id])
            removed_doc_ids.append(obsolete_doc_id)
        if removed_doc_ids:
            db.flush()

        for vdoc in validated_docs:
            existing = existing_docs.get(vdoc.doc_id)
            expected_hashes = [d.chunk_hash for d in vdoc.chunk_drafts]
            existing_chunks_sorted = (
                sorted(existing.chunks, key=lambda c: c.chunk_index)
                if existing is not None
                else []
            )
            existing_hashes = [c.chunk_hash for c in existing_chunks_sorted]


            is_unchanged = (
                existing is not None
                and existing.content_hash == vdoc.content_hash
                and existing.corpus_version == corpus_version
                and existing.is_retrieval_eligible == vdoc.decision.eligible
                and existing.eligibility_reason == vdoc.decision.reason
                and existing.title == vdoc.title
                and existing.category == vdoc.category
                and existing.source_type == vdoc.source_type
                and existing.path == vdoc.rel_path
                and existing.trust_level == vdoc.trust_level
                and existing.status == vdoc.status
                and existing.source_url == vdoc.source_url
                and existing.source_version == vdoc.source_version
                and existing.retrieved_date == vdoc.retrieved_date
                and existing.last_verified_date == vdoc.last_verified_date
                and existing.license == vdoc.license
                and existing.tags_json == vdoc.tags_json
                and existing_hashes == expected_hashes
                and len(existing_chunks_sorted) > 0
            )


            if is_unchanged:
                if embedder is not None and existing.is_retrieval_eligible:
                    _upsert_embeddings_for_chunks(
                        db,
                        existing_chunks_sorted,
                        embedder,
                        chunking_config_id,
                    )
                unchanged_count += 1
                if vdoc.decision.eligible:
                    eligible_docs += 1
                else:
                    excluded_docs += 1
                outcomes.append(
                    DocumentIngestionOutcome(
                        doc_id=vdoc.doc_id,
                        status="unchanged",
                        eligible=vdoc.decision.eligible,
                        eligibility_reason=vdoc.decision.reason,
                        chunk_count=len(existing_chunks_sorted),
                    )
                )
                continue

            if existing is None:
                doc = RagDocument(
                    doc_id=vdoc.doc_id,
                    title=vdoc.title,
                    category=vdoc.category,
                    source_type=vdoc.source_type,
                    path=vdoc.rel_path,
                    content_hash=vdoc.content_hash,
                    trust_level=vdoc.trust_level,
                    status=vdoc.status,
                    source_url=vdoc.source_url,
                    source_version=vdoc.source_version,
                    retrieved_date=vdoc.retrieved_date,
                    last_verified_date=vdoc.last_verified_date,
                    license=vdoc.license,
                    tags_json=vdoc.tags_json,
                    corpus_version=corpus_version,
                    is_retrieval_eligible=vdoc.decision.eligible,
                    eligibility_reason=vdoc.decision.reason,
                )
                db.add(doc)
                db.flush()
            else:
                doc = existing
                doc.title = vdoc.title
                doc.category = vdoc.category
                doc.source_type = vdoc.source_type
                doc.path = vdoc.rel_path
                doc.content_hash = vdoc.content_hash
                doc.trust_level = vdoc.trust_level
                doc.status = vdoc.status
                doc.source_url = vdoc.source_url
                doc.source_version = vdoc.source_version
                doc.retrieved_date = vdoc.retrieved_date
                doc.last_verified_date = vdoc.last_verified_date
                doc.license = vdoc.license
                doc.tags_json = vdoc.tags_json
                doc.corpus_version = corpus_version
                doc.is_retrieval_eligible = vdoc.decision.eligible
                doc.eligibility_reason = vdoc.decision.reason
                for old_chunk in list(doc.chunks):
                    db.delete(old_chunk)
                db.flush()

            new_chunks: list[RagChunk] = []
            for draft in vdoc.chunk_drafts:
                chunk_id = f"{vdoc.doc_id}::chunk-{draft.chunk_index + 1:04d}"
                chunk = RagChunk(
                    chunk_id=chunk_id,
                    document_id=doc.id,
                    doc_id=vdoc.doc_id,
                    chunk_index=draft.chunk_index,
                    section_heading=draft.section_heading,
                    section_path=draft.section_path,
                    text=draft.text,
                    token_count=draft.token_count,
                    chunk_hash=draft.chunk_hash,
                    is_retrieval_eligible=vdoc.decision.eligible,
                    corpus_version=corpus_version,
                )
                db.add(chunk)
                new_chunks.append(chunk)
            db.flush()

            _delete_fts_for_doc(db, vdoc.doc_id)
            _insert_fts_for_chunks(db, doc, new_chunks)

            if embedder is not None and vdoc.decision.eligible:
                _upsert_embeddings_for_chunks(
                    db,
                    new_chunks,
                    embedder,
                    chunking_config_id,
                )

            ingested_count += 1
            chunks_created_total += len(new_chunks)
            if vdoc.decision.eligible:
                eligible_docs += 1
            else:
                excluded_docs += 1
            outcomes.append(
                DocumentIngestionOutcome(
                    doc_id=vdoc.doc_id,
                    status="ingested",
                    eligible=vdoc.decision.eligible,
                    eligibility_reason=vdoc.decision.reason,
                    chunk_count=len(new_chunks),
                )
            )

        run = RagIngestionRun(
            corpus_version=corpus_version,
            corpus_path=str(resolved_root),
            documents_seen=len(validated_docs),
            documents_ingested=ingested_count,
            documents_unchanged=unchanged_count,
            documents_failed=0,
            chunks_created=chunks_created_total,
            eligible_documents=eligible_docs,
            excluded_documents=excluded_docs,
            status="completed",
            details_json=json.dumps(
                {
                    "manifest_hash": manifest_hash,
                    "chunking_config_id": chunking_config_id,
                    "target_tokens": target_tokens,
                    "removed_doc_ids": removed_doc_ids,
                    "embedder_model": embedder.model_id if embedder else None,
                    "embedder_revision": (
                        embedder.model_revision if embedder else None
                    ),
                }
            ),
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()

        return IngestionReport(
            corpus_version=corpus_version,
            corpus_path=str(resolved_root),
            status="completed",
            documents_seen=len(validated_docs),
            documents_ingested=ingested_count,
            documents_unchanged=unchanged_count,
            documents_failed=0,
            chunks_created=chunks_created_total,
            eligible_documents=eligible_docs,
            excluded_documents=excluded_docs,
            outcomes=tuple(outcomes),
        )
    except Exception as exc:
        # Roll back entire snapshot change so previous valid state survives.
        db.rollback()
        failed_run = RagIngestionRun(
            corpus_version=corpus_version,
            corpus_path=str(resolved_root),
            documents_seen=len(validated_docs),
            documents_failed=len(validated_docs),
            status="failed",
            details_json=json.dumps(
                {
                    "stage": "reconcile",
                    "error": str(exc),
                    "manifest_hash": manifest_hash,
                    "chunking_config_id": chunking_config_id,
                }
            ),
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(failed_run)
        db.commit()
        return IngestionReport(
            corpus_version=corpus_version,
            corpus_path=str(resolved_root),
            status="failed",
            documents_seen=len(validated_docs),
            documents_ingested=0,
            documents_unchanged=0,
            documents_failed=len(validated_docs),
            chunks_created=0,
            eligible_documents=0,
            excluded_documents=0,
            outcomes=(
                DocumentIngestionOutcome(
                    doc_id="<snapshot>",
                    status="failed",
                    error=str(exc),
                ),
            ),
        )
