# T08 Batch 5 — External Official Documentation

This batch contains the 15 official documentation summaries listed below. The summaries are newly written paraphrases; they are not copied extracts.

## Inventory

### FastAPI (5)
- EXT-FASTAPI-001 — First Steps and Path Operations
- EXT-FASTAPI-002 — Path and Query Parameters
- EXT-FASTAPI-003 — Request Bodies and Pydantic Models
- EXT-FASTAPI-004 — Testing with TestClient
- EXT-FASTAPI-005 — Error Handling and HTTPException

### Python 3.12 (3)
- EXT-PY-001 — venv
- EXT-PY-002 — pathlib
- EXT-PY-003 — unittest

### SQLAlchemy 2.0 (3)
- EXT-SQLA-001 — ORM Quick Start and Declarative Mapping
- EXT-SQLA-002 — Session Basics and Transactions
- EXT-SQLA-003 — Unique and Check Constraints

### Docker (2)
- EXT-DOCKER-001 — Dockerfile Reference Basics
- EXT-DOCKER-002 — Dockerfile Building Best Practices

### GitHub Actions (2)
- EXT-GHA-001 — Workflow Syntax Basics
- EXT-GHA-002 — Build and Test Python

## Provenance and licensing notes

- Retrieval date recorded for this batch: 2026-12-21.
- FastAPI: MIT license identified from the official FastAPI project documentation/repository.
- Python 3.12: Python Software Foundation License Version 2; documentation examples/code have additional dual-license terms described by Python.
- SQLAlchemy 2.0: SQLAlchemy's documentation copyright page states the documentation site is MIT-licensed. The project package pin 2.0.36 is distinct from the current 2.0 documentation release.
- Docker: current Docker documentation is treated as terms-governed/proprietary for this corpus. These entries are paraphrase-only and must not be expanded with copied passages.
- GitHub Docs: GitHub states its documentation is licensed under a CC-BY license; the cited page does not specify a version, so this batch does not invent one.

The FastAPI documentation is live and does not expose a fixed documentation version on each tutorial page. SQLAlchemy entries target the 2.0 documentation series. Python entries deliberately use the 3.12 documentation because the project targets Python 3.12. These documentation versions must not be confused with the versions of packages installed in the project.

## Hashes and validation

Each document has YAML frontmatter and a SHA-256 `content_hash` calculated over the Markdown body after frontmatter, UTF-8 encoded with LF line endings. Documents are marked `draft` pending repository-level manifest reconciliation and validation.

## Installation

Extract the ZIP from the repository root, preserving the `docs/` folder structure. Do not commit until the complete corpus is validated and reviewed.
