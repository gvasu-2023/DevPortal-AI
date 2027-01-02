# DevPortal AI

**Evaluating Grounded LLM Assistance in a Self-Service Internal Developer Platform: A Controlled Study of Developer Onboarding Efficiency, Configuration Correctness, and Developer Experience**

## Project overview
DevPortal AI is a research prototype of a self-service Internal Developer Platform (IDP) with a service catalog, golden-path project generation, engineering scorecards, T09 documentation ingestion/retrieval, and a T10 Ollama-backed assistant integrated with the T09 lexical and dense retrieval paths. T11 adds structured response checks, refusal handling, citation-reference validation, and deterministic prompt-injection tests. Experiment-mode workflows are not implemented yet. The research will evaluate the incremental effect of grounded assistance over a conventional IDP.

## Research conditions
- A: documentation-only workflow.
- B: conventional IDP without AI.
- C: conventional IDP with grounded RAG assistance.

Primary comparison: B versus C.

## Current status
T01–T09 are complete. T10's assistant implementation is substantially complete but remains in progress pending live Ollama inference validation. T11's refusal, citation-validation, and prompt-injection implementation and tests are accepted. T12–T16 remain separate project tasks; see `docs/TASKS.md`. The conventional IDP foundation includes the FastAPI backend, SQLite data models, service catalog, frontend, golden-path generator, and engineering scorecards. T08 produced frozen corpus version `0.1.0`: 38 Markdown documents (18 internal, 15 external, and 5 synthetic); metadata validation reported 0 issues and hash validation reported 0 failures. Of these, 36 are eligible for normal retrieval and the adversarial pair is excluded. T09 implements ingestion, chunking, FTS5 lexical retrieval, dense embeddings/retrieval, eligibility filtering, and retrieval evaluation.

The latest verified T09 backend suite had 125 passed and one non-fatal Starlette/AnyIO `BlockingPortal` deprecation warning (10.99 seconds). `pip check` reported no broken requirements; `git diff --check` was clean. Verified environment: Python 3.12.7, PyTorch 2.14.1+cpu, Transformers 5.27.1, Sentence Transformers 6.3.0, and CUDA unavailable.

MiniLM and BGE each have one recorded run on retrieval dataset v1.1.0. BGE had higher dense ranking metrics in this comparison; MiniLM had lower measured dense latency. This is descriptive single-run evidence, not proof of statistical significance or repeatability, and does not establish a universally superior model. The lexical results were effectively identical. T16 (study protocol, task set, rubrics, and pilot) remains planned and not started. T11 citation checks verify reference identity and quote occurrence, not semantic entailment; relevance and refusal decisions remain model-dependent. T11 prompt-injection tests use deterministic mocked outputs, do not establish complete injection resistance, and did not include live Ollama inference. See `docs/TASKS.md` and `docs/SESSION_LOG.md`.

## Documentation
- `AGENTS.md` — agent and contributor rules.
- `docs/SPEC.md` — project specification.
- `docs/TASKS.md` — task register and acceptance criteria.
- `docs/DECISIONS.md` — proposed and approved decisions.
- `docs/SESSION_LOG.md` — factual progress record.

## Technical baseline
Python 3.12, FastAPI, SQLite/SQLAlchemy, SQLite FTS5, NumPy, Sentence Transformers, HTML/CSS/JavaScript, pytest, Git, and Docker/WSL2 where required. T09 runs embedding inference on CPU and has pinned model revisions. The Ollama assistant integration is implemented; live inference and performance validation remain pending under T10.

Backend dependencies are pinned in `backend/requirements.txt`. Windows PowerShell examples below assume Python 3.12 and use the project virtual environment.

## Setup and verification

From the repository root:

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -v
```

The requirements pin CPU PyTorch and the embedding dependencies. The latest verified backend run was 125 passed with one non-fatal Starlette/AnyIO deprecation warning.

Start the API from `backend`:

```powershell
python -m uvicorn app.main:app --reload
```

The retrieval endpoints are `GET /retrieval/models`, `POST /retrieval/lexical`, and `POST /retrieval/dense`; interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Ingest the frozen corpus

Run from `backend` after installing dependencies. This reads `docs/corpus/` and writes the local SQLite database `backend/devportal.db`; it does not edit corpus documents or the manifest. The model revision is pinned explicitly:

```powershell
python scripts\ingest_corpus.py --with-embeddings --model-id sentence-transformers/all-MiniLM-L6-v2 --model-revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41
```

To index BGE instead, use `--model-id BAAI/bge-small-en-v1.5 --model-revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`. Ingestion defaults to the heading-aware 400-token target and reports document counts, eligibility, and failures.

## Run the retrieval benchmark

The benchmark runner creates a temporary SQLite database, ingests the frozen corpus, and evaluates lexical plus the selected dense model over the same dataset. Run from `backend`; use distinct output paths for any reruns so existing evidence is preserved:

```powershell
New-Item -ItemType Directory -Force benchmark-results | Out-Null
python scripts\run_retrieval_benchmark.py --dataset benchmarks\retrieval_v1.json --model-id sentence-transformers/all-MiniLM-L6-v2 --model-revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 --output benchmark-results\minilm_results_v1_1_0_rerun.json
python scripts\run_retrieval_benchmark.py --dataset benchmarks\retrieval_v1.json --model-id BAAI/bge-small-en-v1.5 --model-revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a --output benchmark-results\bge_results_v1_1_0_rerun.json
```

Dataset v1.1.0 contains 40 queries, document-level grades 0–3, binary threshold 1, and K values 1/3/5. Unjudged documents are excluded from the judged ranking during metric calculation; judgment coverage and unjudged counts are reported separately. The recorded v1.1.0 outputs are `backend/benchmark-results/minilm_results_v1_1_0.json` and `backend/benchmark-results/bge_results_v1_1_0.json`. The unversioned `minilm_results.json` and `bge_results.json` are historical v1.0.0 evidence and must not be mixed with v1.1.0 comparisons.

## Research integrity
No participant results, model performance numbers, journal acceptance, or guide approvals are claimed in this repository unless supported by actual records.
