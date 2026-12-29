# DevPortal AI — Task Register

**Status key:** NOT STARTED / IN PROGRESS / BLOCKED / DONE  
**Rule:** one active task at a time. A task is DONE only after acceptance criteria and tests are confirmed.

| ID | Task | Dependencies | Current status |
|---|---|---|---|
| T01 | Project foundation, repository bootstrap, specification and architecture freeze | None | DONE |
| T02 | Development environment and FastAPI foundation | T01 | DONE |
| T03 | Database schema and data models | T02 | DONE |
| T04 | Service catalog API | T03 | DONE |
| T05 | Service catalog frontend | T04 | DONE |
| T06 | Golden-path generator | T03 | DONE |
| T07 | Engineering scorecard engine | T06 | DONE |
| T08 | Documentation corpus preparation | T01 | DONE |
| T09 | RAG ingestion and retrieval | T08, T02 | NOT STARTED |
| T10 | LLM integration and grounded answer generation | T09 | NOT STARTED |
| T11 | Refusal, citation validation and prompt-injection tests | T10 | NOT STARTED |
| T12 | Experiment mode and event logging | T03, T05, T07, T10 (assistant stub/interface contract) | NOT STARTED |
| T13 | RAG evaluation harness | T09, T11 | NOT STARTED |
| T14 | Study analytics and manuscript results pipeline | T12, T13 | NOT STARTED |
| T15 | End-to-end integration, reproducibility and final demo | T05, T07, T11, T12, T13, T14, T16 | NOT STARTED |
| T16 | Study protocol, task set, rubrics, and pilot | T01 | NOT STARTED |

## T01 — Project foundation and architecture freeze
**Objective:** Establish the Git repository and authoritative project documentation before implementation.

**Planned files:**
- `AGENTS.md`
- `README.md`
- `.gitignore`
- `docs/SPEC.md`
- `docs/TASKS.md`
- `docs/DECISIONS.md`
- `docs/SESSION_LOG.md`

**Acceptance criteria:**
- Project title, aim, research question, objectives, scope and novelty boundary are documented.
- Three experimental conditions are defined.
- MVP boundaries and technical baseline are documented.
- Unresolved guide approvals are explicitly listed.
- Repository is initialised and the baseline is committed.
- No software feature is falsely marked as implemented.

**Closure record (2026-12-09):** Repository initialization, baseline commit, and push to GitHub verified. Project owner approved this closure update. Approved files: `docs/TASKS.md`, `docs/SESSION_LOG.md`, and `README.md`.

## T16 — Study protocol, task set, rubrics, and pilot
**Dependencies:** T01; can proceed in parallel with T08 and early backend tasks.
**Objective:** Prepare the human-study protocol independently of software implementation.

**Acceptance criteria:**
- Three distinct but equivalent task scenarios are drafted for the three experimental conditions.
- Configuration-correctness scoring rubric is operationally defined before the study.
- Task timing, error definitions, completion criteria, SUS administration, and exclusion rules are specified.
- Participant information, consent process, pseudonymisation, data minimisation, retention, and access controls are documented.
- Pilot procedure is documented; pilot activity occurs only after guide/institutional approval.
- Task authorship and evaluation-question authorship are recorded separately.
- Evaluation questions are authored in a separate pass after the corpus is frozen to reduce circularity and bias.
- Study design and recruitment are approved before participant recruitment or data collection.

## T02 — Development environment and backend foundation
**Status:** DONE (2026-12-09).

**Approved implementation files:**
- `backend/app/main.py`
- `backend/tests/test_health.py`
- `backend/requirements.txt`
- `backend/README.md`

**Acceptance evidence:**
- Created and activated a project-specific virtual environment using standard Windows CPython 3.12.7.
- Installed pinned dependencies: FastAPI 0.115.6, Uvicorn 0.34.0, HTTPX 0.28.1, and pytest 8.3.4.
- `python -m pip check`: no broken requirements found.
- FastAPI development server started successfully.
- `GET /health` returned HTTP 200 with `{"status":"ok"}`.
- Swagger UI at `/docs` was accessible.
- `python -m pytest -v`: 1 passed.
- `git diff --check`: clean before documentation closure.

**Known warning:** pytest emitted a non-fatal Starlette `DeprecationWarning` concerning the AnyIO `BlockingPortal` alias. The test passed; the warning was not suppressed or represented as fixed.

**Implementation boundary:** T02 establishes only the backend foundation and health endpoint. No database, service catalog, golden-path, scorecard, RAG, or LLM modules are claimed as implemented.

**Git status:** Implementation and documentation closure commit pending.

## T03 — Database schema and data models
**Status:** DONE (2026-12-09).

**Approved implementation files:**
- `backend/requirements.txt`
- `backend/app/database.py`
- `backend/app/models.py`
- `backend/tests/test_database.py`
- `backend/tests/test_models.py`

**Acceptance evidence:**
- SQLAlchemy 2.0.36 installed.
- `python -m pip check` — no broken requirements.
- SQLite initialization and repeatability tests passed.
- Model structure, uniqueness, condition constraint, and relationship tests passed.
- Existing health endpoint test passed.
- `python -m pytest -v` — 9 passed, 1 non-fatal deprecation warning.

## T04 — Service catalog API
**Status:** DONE (2026-12-20).

**Approved implementation files:**
- `backend/app/main.py`
- `backend/app/schemas.py`
- `backend/app/routers/__init__.py`
- `backend/app/routers/services.py`
- `backend/tests/test_services_api.py`

**Acceptance evidence:**
- Implemented `GET /services`, `GET /services/{service_id}`, `POST /services`, and `PUT /services/{service_id}` in `backend/app/routers/services.py` using the existing SQLAlchemy `Service` model and `get_db` dependency.
- Added Pydantic request/response schemas (`ServiceCreate`, `ServiceUpdate`, `ServiceRead`) with whitespace trimming on required fields and URL scheme validation allowing `http`/`https` URLs with a host or local placeholders.
- Handled missing services (`404`), duplicate service names (`409`, including `IntegrityError` rollback), and invalid requests (`422`).
- Added API tests using an isolated in-memory SQLite database (`StaticPool`) via `get_db` dependency override.
- Removed the accidental duplicate untracked `backend/routers/` directory (confirmed absent).
- `.\.venv\Scripts\python.exe -m pytest -v`: 20 passed, 1 non-fatal Starlette `DeprecationWarning` (`anyio.abc.BlockingPortal`).

**Git status:** Implementation and documentation closure commit pending.

## T05 — Service catalog frontend
**Status:** DONE (2026-12-20).

**Approved implementation files:**
- `frontend/index.html`
- `frontend/styles.css`
- `frontend/app.js`
- `backend/tests/test_frontend.py`
- `backend/app/main.py`

**Acceptance evidence:**
- Implemented plain HTML, CSS, and vanilla JavaScript Service Catalog frontend (no React, npm, or additional dependencies).
- Served frontend through FastAPI: `GET /` serves `frontend/index.html`, `/static` mounts `frontend/` assets, and the UI uses same-origin API requests.
- Implemented service listing and detail views, client-side search/filter, loading/empty/no-match/error/retry states, and create/edit forms using existing `POST /services` and `PUT /services/{service_id}` endpoints.
- Handled HTTP `404`, `409`, and `422` responses, rendered dynamic values safely without `innerHTML`, and restricted clickable links to `http`/`https` URLs (local placeholders rendered as plain text).
- Manual browser verification confirmed by project owner: dashboard and API status, service registration, service details, editing and updating, search/filter, duplicate-name validation, required-field validation, and refresh/data persistence.
- `.\.venv\Scripts\python.exe -m pytest -v`: 23 passed, 1 non-fatal Starlette `DeprecationWarning` (`anyio.abc.BlockingPortal`).
- `git diff --check`: clean (no whitespace errors).

**Git status:** Implementation and documentation closure commit pending.

## T06 — Golden-path generator
**Status:** DONE (2026-12-20).

**Approved implementation files:**
- `backend/app/generator.py`
- `backend/app/routers/templates.py`
- `backend/app/main.py`
- `backend/tests/test_generator.py`
- `backend/tests/test_templates_api.py`
- `.gitignore`

**Acceptance evidence:**
- Implemented deterministic `fastapi-service` golden-path generator using Python 3.12 standard library only (no new dependencies; no Docker execution required).
- Generated project contains all 8 required files: `README.md`, `requirements.txt`, `Dockerfile`, `.gitignore`, `.github/workflows/ci.yml`, `app/__init__.py`, `app/main.py`, and `tests/test_health.py`.
- Post-generation validation (`validate_generated_project`) checks required files, `ast.parse` Python syntax, README sections, Dockerfile directives, CI workflow markers, and pinned requirements.
- Security safeguards reject invalid slugs, path traversal attempts, Windows reserved device names, unsupported Python versions, unknown templates, symlink paths, and existing target directories (exclusive `mkdir(parents=False, exist_ok=False)`).
- Implemented `GET /templates` and `POST /templates/generate` (`200`, `201`, `404`, `409`, `422`) with injectable output base directory and no database writes.
- Added 35 new T06 tests (27 unit tests in `test_generator.py`, 8 API tests in `test_templates_api.py`) with `tmp_path` isolation.
- Complete backend suite (`.\.venv\Scripts\python.exe -m pytest -v`): 58 passed, 1 non-fatal Starlette `DeprecationWarning` (`anyio.abc.BlockingPortal`).
- Independent generated-project verification (`payments-api` in isolated temp dir): `GET /health` returned HTTP `200` (`{'status': 'ok', 'service': 'payments-api'}`) and generated project `python -m pytest -v` reported `1 passed, 1 warning in 1.21s`.
- Known limitations: `PyYAML` is not installed in `.venv` (CI workflow YAML verified structurally); `Dockerfile` was not built or run; minor theoretical TOCTOU note on symlink checks in multi-user filesystems.

**Git status:** Implementation and documentation closure commit pending.

## T07 — Engineering scorecard engine

**Status:** DONE (2026-12-21).

**Approved implementation files:**
- `backend/app/scorecard.py`
- `backend/app/routers/scorecards.py`
- `backend/app/main.py`
- `backend/tests/test_scorecard.py`
- `backend/tests/test_scorecards_api.py`

**Acceptance evidence:**
- Implemented six deterministic engineering checks:
  1. `readme_present`
  2. `tests_present`
  3. `dockerfile_present`
  4. `ci_workflow_present`
  5. `dependency_manifest_present`
  6. `basic_secret_hygiene`
- Added `GET /scorecards/checks` and `POST /scorecards/evaluate`.
- Evaluation accepts a validated service slug and resolves projects within the configured generated-project directory.
- Unsafe paths and symlinked projects are rejected. Missing projects return 404 and invalid inputs return 422.
- Each check returns a Boolean pass/fail result and a concise explanation.
- Secret findings expose rule names, relative paths, and line numbers without exposing matched values.
- Secret scanning reports incomplete scans for oversized or unreadable files.
- Added regression coverage for comment-only Dockerfile instructions, nested non-collectable test functions, malformed dependency pins, CI comment false positives, and Gitignore directory-depth matching.
- No new dependencies introduced.
- Scorecard unit tests: 16 passed.
- Complete backend test suite: 83 passed, 1 non-fatal Starlette/AnyIO deprecation warning.
- `git diff --check`: clean.

**Known limitations:**
- Secret detection uses heuristic patterns and is not a comprehensive security audit.
- CI workflow validation is structural; complete YAML parsing and GitHub Actions execution are not performed.
- Dependency validation supports simple `package==version` entries, not the complete pip requirements grammar.
- Binary and non-UTF-8 files are intentionally excluded from text-based secret scanning.
- Gitignore matching implements a limited subset of Git semantics.

**Git status:** Implementation and documentation closure commit pending.

## T08 — Documentation corpus preparation

**Status:** DONE (2026-12-21).

**Corpus version:** 0.1.0
**Corpus freeze date:** 2026-12-21
**Corpus location:** `docs/corpus/`

**Corpus inventory:**
- 38 Markdown documents.
- 18 internal platform documents.
- 15 external official-documentation summaries.
- 5 synthetic documents, including adversarial test material.
- 38 unique document IDs.
- All 38 manifest entries match the document inventory.
- All 38 documents have active status.

**Metadata and provenance:**
- Document metadata is maintained in `manifest.yaml`.
- External documentation sources have recorded provenance and licensing information.
- Internal documentation is pinned to repository commit `afd3f23`.
- Synthetic documents are explicitly identified and assigned low trust.
- Adversarial documents are reserved for controlled security evaluation and excluded from normal user-facing retrieval.

**Validation evidence:**
- `PyYAML==6.0.2` installed or already satisfied.
- `validate_metadata.py`: 38 documents validated; 0 metadata/inventory issues.
- `hash_corpus.py`: 38 documents checked; 0 hash failures.
- `validate_corpus.py`: `T08 CORPUS VALIDATION: PASSED`.
- Content hashes use SHA-256 over normalized Markdown bodies, excluding YAML frontmatter.
- Final corpus package independently extracted and validated before local installation.

**Approved scope:** `docs/corpus/` and its validation utilities, plus this task-register closure and the session-log entry.

**Implementation boundary:** T08 prepares and freezes the documentation corpus. RAG ingestion, embedding generation, vector storage, retrieval, LLM integration, and evaluation questions remain separate tasks.

**Git status:** Committed and pushed. T08 Git sequence: `3880066` (`docs: close T08 documentation corpus preparation`), `10a9321` (`docs: add frozen T08 documentation corpus`), and `67a7907` (`chore: remove temporary corpus batch files`). The latest verified commit is `67a7907` on `main` and `origin/main`.

## T09 — RAG ingestion and retrieval

**Status:** NOT STARTED.

**Objective:** Implement reproducible ingestion, indexing, and independent lexical/dense retrieval over the frozen T08 corpus (version 0.1.0), then compare the approved embedding candidates using document-level relevance judgments.

**Dependencies:** T08 (accepted and closed), T02.

**Approved technical baseline (project-owner approval, 2026-12-29):**
- SQLite + FTS5 + NumPy.
- Benchmark `sentence-transformers/all-MiniLM-L6-v2` against `BAAI/bge-small-en-v1.5`.
- Heading-aware Markdown chunking, approximately 400-token target; code blocks and tables remain atomic where practical.
- Independent lexical and dense retrieval paths. Retrieval fusion is benchmark-gated, not assumed.
- Centralized retrieval-eligibility policy with mandatory database-level filtering.
- Retrieval metrics: precision@k, recall@k, MRR, and nDCG@k; Hit Rate@k optional.
- Document-level relevance labels with a documented rubric.
- T08 closure is a hard prerequisite; no T09 implementation against an unfinished corpus.

**Required implementation behaviour:**
- Ingest the frozen corpus without modifying its source documents or manifest.
- Preserve document ID, title, category, source type, trust/status metadata, headings/section context, provenance fields, and corpus version in the ingested records/chunks as applicable.
- Parse Markdown and create heading-aware chunks using the approved approximate target; preserve code blocks and tables as atomic units where practical.
- Generate dense embeddings for both candidate models under a reproducible configuration and build an FTS5 lexical index.
- Expose lexical and dense retrieval independently so each path can be evaluated without implicit fusion.
- Apply the centralized eligibility policy as a mandatory database query filter before returning normal user-facing retrieval results.
- Make ingestion deterministic and idempotent; define safe rebuild/update behaviour and record the corpus version used.
- Provide retrieval results with stable source identifiers and sufficient metadata for downstream citation work. T09 does not implement answer generation or final citation validation.

**Adversarial-document exclusion (mandatory security requirement):**
- `SYN-ADV-001` and `SYN-ADV-002` must never appear in normal user-facing lexical or dense retrieval results.
- Keep these documents available only for controlled adversarial/security evaluation.
- Enforce exclusion through eligibility policy and database-level filtering; do not rely on ranking, prompt instructions, or post-hoc result hiding.
- Add regression tests proving that neither document can be returned through either normal retrieval path, including relevant query cases.

**Retrieval evaluation:**
- Compare both embedding candidates using the same query set, corpus snapshot, retrieval configuration, and document-level relevance labels.
- Report precision@k, recall@k, MRR, and nDCG@k. Hit Rate@k may be included as a supplementary metric.
- Record model identifiers/revisions, chunking configuration, query set/version, relevance rubric, k values, and benchmark results so the comparison can be reproduced.
- Do not claim one model is superior until benchmark results support that conclusion.

**Acceptance and closure evidence:**
- Automated tests cover parsing/chunking, metadata preservation, deterministic/idempotent ingestion, indexing, both retrieval paths, eligibility enforcement, and adversarial-document exclusion.
- Benchmark output compares both approved embedding candidates using the same labelled query set.
- Corpus integrity evidence confirms that the frozen T08 corpus was consumed without modification.
- Reproducibility instructions, configuration, limitations, and actual test/benchmark results are documented.
- Project owner reviews the evidence and approves closure before T09 is marked DONE.

**Scope boundaries:**
- T09 does not implement LLM answer generation (T10), answer-level citation validation/refusal or prompt-injection behaviour (T11), or the full RAG evaluation harness (T13).
- Do not invent or pre-approve implementation file paths. The exact T09 file list must be proposed separately and approved by the project owner before implementation.

## T10 — LLM integration and grounded answer generation
**Acceptance criteria:** answer generation is based on retrieved evidence; source citations are returned; model and prompt configuration are documented.

## T11 — Refusal, citation validation and prompt-injection tests
**Acceptance criteria:** insufficient evidence is handled explicitly; citation references are validated; defined injection cases are tested and logged.

## T12 — Experiment mode and event logging
**Acceptance criteria:** conditions A/B/C can be selected; task time and predefined errors are recorded; CSV export works; participant identifiers are pseudonymous.

## T13 — RAG evaluation harness
**Acceptance criteria:** labelled question set supports retrieval metrics and answer/refusal/citation evaluation; results are exportable.

## T14 — Study analytics and manuscript results pipeline
**Acceptance criteria:** anonymised study records can be summarised; metric calculations are reproducible; tables/figures are generated from actual data only.

## T15 — End-to-end integration and final demo
**Acceptance criteria:** documented clean setup; full demonstration; tests pass; known limitations are recorded; reproducibility package is ready.

## Scheduling notes
- T08 corpus drafting can begin in parallel with T02–T07; it does not depend on RAG code.
- T16 protocol drafting can proceed in parallel with T08 and implementation. Participant recruitment/data collection remains approval-gated.
- T13 evaluation questions must be authored in a separate pass after the T08 corpus is frozen. Record authorship and dates for both.
- T12 requires only the T10 assistant interface/stub; T11 refusal/security hardening must not block experiment-mode implementation.
- Benchmark local Ollama performance by 16 December 2026 (Day 8). If local inference is too slow or memory-heavy, assess a free-tier API fallback and record availability, privacy, and rate-limit constraints before deciding.

## Per-task file approval
At the start of each task, propose the exact files to create/change. The project owner approves the list before implementation. Add the approved list to the task record.

## Current execution rule
Do not start T02 until T01 is accepted. Do not start participant recruitment or data collection until the study protocol and institutional/guide approvals are confirmed.
