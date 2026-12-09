# DevPortal AI

**Evaluating Grounded LLM Assistance in a Self-Service Internal Developer Platform: A Controlled Study of Developer Onboarding Efficiency, Configuration Correctness, and Developer Experience**

## Project overview
DevPortal AI is a research prototype of a self-service Internal Developer Platform (IDP) with a service catalog, golden-path project generation, engineering scorecards, and a documentation-grounded RAG assistant. The research evaluates the incremental effect of the assistant over a conventional IDP.

## Research conditions
- A: documentation-only workflow.
- B: conventional IDP without AI.
- C: conventional IDP with grounded RAG assistance.

Primary comparison: B versus C.

## Current status
Research planning and repository bootstrap are complete. T01 is closed. T02 is also complete: the Python 3.12.7 backend environment, pinned dependencies, FastAPI application, health endpoint, smoke test, and backend setup documentation have been implemented and verified. The health endpoint returned HTTP 200, and the automated test suite reported 1 passed. A non-fatal Starlette/AnyIO deprecation warning remains documented in `docs/TASKS.md`. T03 (database schema and data models) is the next implementation task. The documentation corpus (T08) and study protocol (T16) may be drafted in parallel with implementation; evaluation questions are prepared separately after the corpus is frozen. See `docs/SESSION_LOG.md`.

## Documentation
- `AGENTS.md` — agent and contributor rules.
- `docs/SPEC.md` — project specification.
- `docs/TASKS.md` — task register and acceptance criteria.
- `docs/DECISIONS.md` — proposed and approved decisions.
- `docs/SESSION_LOG.md` — factual progress record.

## Planned technology baseline
Python 3.12, FastAPI, SQLite, SQLAlchemy, Chroma, sentence-transformers, local Ollama subject to performance testing, HTML/CSS/JavaScript, pytest, Git, and Docker/WSL2 where required.

Exact dependency versions will be pinned after compatibility testing.

## Research integrity
No participant results, model performance numbers, journal acceptance, or guide approvals are claimed in this repository unless supported by actual records.
