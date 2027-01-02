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
| T09 | RAG ingestion and retrieval | T08, T02 | DONE |
| T10 | LLM integration and grounded answer generation | T09 | IN PROGRESS |
| T11 | Refusal, citation validation and prompt-injection tests | T10 | DONE |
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

**Status:** DONE (2026-12-31).

**Objective:** Implement reproducible ingestion, indexing, and independent lexical/dense retrieval over the frozen T08 corpus (version 0.1.0), then compare the approved embedding candidates using document-level relevance judgments.

**Dependencies:** T08 (accepted and closed), T02.

**Implemented behaviour:**
- Reads the frozen T08 manifest and Markdown without changing corpus files; validates manifest/document identity and content hashes before database mutation.
- Persists document provenance and corpus metadata in SQLite, creates deterministic heading-aware chunks with the `v1:target=400:regex_word_punct_v1` configuration, and atomically reconciles snapshots. Fenced code blocks and Markdown tables stay intact, including as oversized standalone chunks; oversized prose is split. No chunk overlap is applied.
- Uses SQLite FTS5 for lexical search and normalized 384-dimensional Sentence Transformers vectors stored as little-endian float32 blobs for NumPy cosine-similarity search. Model identity, revision, and chunking configuration are part of embedding identity.
- Exposes independent `GET /retrieval/models`, `POST /retrieval/lexical`, and `POST /retrieval/dense` APIs. No fusion or answer generation is implemented in T09.
- Applies the centralized eligibility policy in both retrieval database queries before ranking/limit. Only active internal, external, and synthetic categories are allowed; `SYN-ADV-001`, `SYN-ADV-002`, and `synthetic-adversarial` source type are excluded. Other active synthetic documents remain eligible even at low trust.
- Evaluates document-level grades 0–3 with binary relevance threshold 1 at K=1, 3, and 5. Unjudged documents are removed from the judged ranking for metric calculation; judgment coverage and unjudged retrieved counts are reported separately.

**Acceptance and verification evidence:**
- T09 implementation is in `backend/app/rag/`, `backend/app/rag_models.py`, `backend/app/routers/retrieval.py`, `backend/scripts/ingest_corpus.py`, and `backend/scripts/run_retrieval_benchmark.py`; focused regression tests are in `backend/tests/test_rag_*.py` and `backend/tests/test_retrieval_api.py`.
- Latest verified backend suite: 125 passed, one non-fatal Starlette/AnyIO `BlockingPortal` deprecation warning; runtime 10.99 seconds. `pip check` reported no broken requirements and `git diff --check` was clean.
- Verified environment: Python 3.12.7, PyTorch 2.14.1+cpu, Transformers 5.27.1, Sentence Transformers 6.3.0, CUDA unavailable/False. The requirements file pins CPU PyTorch and model dependencies.
- Both v1.1.0 benchmark outputs record 40 queries over 38 documents (36 eligible, 2 excluded), corpus 0.1.0, target 400, identical dataset SHA-256 `e8aaea67a2b5a0ee4775918a5fd460ec93a911938344336293bf2f10eb18858b`, and manifest hash `12d53fb593f67bdd099e8ab7ed5d1219dfec2291545c7e852b72ac7085ee6050`.

| Dense model (recorded revision) | Ingest seconds | Mean dense latency (ms) | MRR | P@1 / P@3 / P@5 | R@5 | nDCG@5 |
|---|---:|---:|---:|---|---:|---:|
| MiniLM `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` | 49.207 | 25.495 | 1.000 | 0.725 / 0.975 / 1.000 | 0.825 | 0.890820 |
| BGE `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` | 27.437 | 39.722 | 1.000 | 0.825 / 1.000 / 1.000 | 0.837500 | 0.913495 |

The lexical results were effectively identical in both recorded runs: MRR 0.975; P@1/P@3/P@5 0.900/0.975/0.975; R@5 0.754167; nDCG@5 0.902571. The v1.1.0 output files are `backend/benchmark-results/minilm_results_v1_1_0.json` and `backend/benchmark-results/bge_results_v1_1_0.json`. The unversioned `minilm_results.json` and `bge_results.json` are historical dataset v1.0.0 evidence and are not part of the v1.1.0 comparison.

**Interpretation and limitations:** These are one recorded run per model. BGE had higher dense ranking metrics in this comparison; MiniLM had lower measured dense latency. This does not establish statistical significance, repeatability, or a universally superior model. Dataset metadata says independent review for Q25–Q40 is not yet complete; no independent relevance assessment or inter-rater reliability is claimed.

**Scope boundaries:** T09 covers ingestion, indexing, retrieval, and retrieval evaluation only. LLM answer generation (T10), answer-level citation/refusal and prompt-injection behaviour (T11), and the broader evaluation harness (T13) remain separate tasks. T09 completion does not mean the research project is complete.

## T10 — LLM integration and grounded answer generation

**Status:** IN PROGRESS — implementation substantially complete; live Ollama inference remains unverified.

**Dependencies:** T09.

**Implemented behaviour:**
- Added `POST /assistant/answer` using existing T09 lexical or dense retrieval, bounded evidence prompt construction, and configurable Ollama chat integration.
- Returns structured citations generated from retrieved result metadata; no-evidence retrieval returns a controlled response without an Ollama generation request.
- Model and prompt configuration is defined in backend code/configuration. T10 does not close T11 refusal-policy, citation-validation, or security-evaluation work.

**Verification evidence:**
- Focused T10 tests: 21 passed, 1 non-fatal warning.
- Full backend suite: 146 passed, 1 non-fatal warning.
- API no-evidence smoke test passed; no generation request was made.

**Outstanding validation:** Live Ollama model inference has not been tested. Keep T10 IN PROGRESS until its remaining acceptance criteria are verified.

**Next implementation task at the time of this T10 record:** T11 — Refusal, citation validation and prompt-injection tests. T11 was NOT STARTED then and has since been completed and accepted (see the T11 record below).

## T11 — Refusal, citation validation and prompt-injection tests
**Status:** DONE — implementation and testing accepted.

**Acceptance criteria and verified behaviour:**
- The assistant returns a controlled response without generation when retrieval returns no eligible evidence; when evidence is retrieved but considered insufficient, refusal is model-dependent.
- Structured model outputs are validated for format, citation-reference identity, and occurrence of supporting quotes in the referenced retrieved chunks. Invalid, malformed, missing, or fabricated references fail closed.
- Deterministic mocked tests cover defined indirect prompt-injection content, adversarial model outputs, irrelevant retrieved evidence, duplicate JSON keys, and API regression behaviour.
- Existing lexical and dense retrieval paths, the assistant endpoint, controlled Ollama error handling, and no-evidence short-circuit remain covered by tests.

**Verification evidence:**
- Six approved implementation/test files changed.
- Focused T11 tests: 39 passed.
- Full backend suite: 172 passed.
- `git diff --check`: clean.
- Both test runs emitted one existing non-fatal Starlette/AnyIO deprecation warning.

**Limitations:** Citation validation establishes reference identity and quote occurrence, not semantic entailment. Relevance and refusal decisions remain model-dependent. Prompt-injection tests use deterministic mocked outputs and do not prove complete injection resistance. No live Ollama inference validation was performed as part of T11.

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
