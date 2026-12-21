# DevPortal AI

**Evaluating Grounded LLM Assistance in a Self-Service Internal Developer Platform: A Controlled Study of Developer Onboarding Efficiency, Configuration Correctness, and Developer Experience**

## Project overview
DevPortal AI is a research prototype of a self-service Internal Developer Platform (IDP) with a service catalog, golden-path project generation, and engineering scorecards. A documentation-grounded RAG assistant is planned; it is not implemented yet. The research will evaluate the incremental effect of the assistant over a conventional IDP.

## Research conditions
- A: documentation-only workflow.
- B: conventional IDP without AI.
- C: conventional IDP with grounded RAG assistance.

Primary comparison: B versus C.

## Current status
T01–T08 are complete. The conventional IDP foundation includes the FastAPI backend, SQLite data models, service catalog, frontend, golden-path generator, and engineering scorecards. T08 produced frozen corpus version `0.1.0`: 38 Markdown documents (18 internal, 15 external, and 5 synthetic); metadata validation reported 0 issues and hash validation reported 0 failures.

The latest verified Git history includes the T07 scorecard commit `afd3f23`, followed by T08 commits `3880066`, `10a9321`, and `67a7907`; `main` was synchronized with `origin/main` and the working tree was clean. The full backend suite was previously verified at 83 passed with one non-fatal Starlette/AnyIO deprecation warning.

**T09 — RAG ingestion and retrieval — is the next planned task.** RAG ingestion/retrieval, LLM answer generation, citations, refusal behavior, and experiment-mode workflows are not implemented. T16 (study protocol, task set, rubrics, and pilot) remains planned and not started. See `docs/TASKS.md` and `docs/SESSION_LOG.md`.

## Documentation
- `AGENTS.md` — agent and contributor rules.
- `docs/SPEC.md` — project specification.
- `docs/TASKS.md` — task register and acceptance criteria.
- `docs/DECISIONS.md` — proposed and approved decisions.
- `docs/SESSION_LOG.md` — factual progress record.

## Planned technology baseline
Python 3.12, FastAPI, SQLite, SQLAlchemy, Chroma, sentence-transformers, local Ollama subject to performance testing, HTML/CSS/JavaScript, pytest, Git, and Docker/WSL2 where required.

The implemented backend dependencies are pinned in `backend/requirements.txt`. RAG dependencies and any model/runtime choices remain unselected and will be evaluated before implementation.

## Research integrity
No participant results, model performance numbers, journal acceptance, or guide approvals are claimed in this repository unless supported by actual records.
