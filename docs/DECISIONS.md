# DevPortal AI — Decision Register

**Status:** Initial proposals retained; T09 technical baseline approved by project owner. Guide approval remains subject to the applicable academic review.
**Last updated:** 29 December 2026

| ID | Topic | Proposed decision | Status |
|---|---|---|---|
| D001 | Research contribution | Controlled evaluation of incremental benefit from grounded, cited, refusal-capable LLM assistance over a conventional IDP | PROPOSED |
| D002 | Experimental conditions | A documentation-only; B conventional IDP; C conventional IDP + RAG assistant | PROPOSED |
| D003 | Primary comparison | B versus C; A is a baseline | PROPOSED |
| D004 | Study design | Consider a three-condition Latin-square/counterbalanced design for 18 participants: six condition orders with three participants per order; requires three equivalent task variants and guide approval. Assess carryover and learning effects. | PENDING |
| D005 | Participants | Target 15–18; exploratory, not statistically conclusive | PENDING |
| D006 | Golden paths | One complete template first; second only after first is stable | PROPOSED |
| D007 | Frontend | Plain HTML/CSS/JavaScript for MVP | PROPOSED |
| D008 | Usability measure | SUS; do not add NASA-TLX unless guide requests it | PENDING |
| D009 | Backend/database | FastAPI + SQLite + SQLAlchemy | PROPOSED |
| D010 | Retrieval store | Chroma, subject to environment compatibility | SUPERSEDED by implemented D015 (SQLite/FTS5 + NumPy) |
| D011 | LLM runtime | Local Ollama if measured latency/memory is acceptable | PENDING |
| D012 | Infrastructure | Local-first; Docker/WSL2 where needed; Kubernetes out of scope | PROPOSED |
| D013 | Academic outcome | SCI/Scopus journal route selected by student; specific journal and institutional evidence requirements need guide confirmation | STUDENT-SELECTED / GUIDE CONFIRMATION REQUIRED |
| D014 | Journal deadline | Work toward early manuscript submission; journal acceptance by 1 March cannot be guaranteed | EXTERNAL DEPENDENCY |

## Questions requiring guide confirmation
1. Is the approved study design within-subject or between-subject?
2. What participant recruitment and ethics/consent process is required?
3. Is SUS sufficient, or is another workload measure required?
4. Which journal targets are acceptable to the department, and what exactly counts as acceptable evidence by 1 March 2027?
5. Is the journal route mandatory, and are there approved alternatives if the journal review timeline exceeds the institutional deadline?
6. Would a three-condition Latin-square/counterbalanced design with three equivalent tasks be acceptable for the target of 18 participants?
7. What evidence is accepted by 1 March 2027 for the journal route: submission receipt, editorial acknowledgement, under-review status, or actual acceptance?

## Change control
Any change to scope, study design, evaluation metrics, target participant count, or academic outcome route must be recorded here with date, rationale, and approval status.


## Approved T09 technical baseline

The following decisions were explicitly approved by the project owner on 29 December 2026. T09 implementation was verified on 31 December 2026; implemented details are recorded below.

| ID | Topic | Approved decision | Status |
|---|---|---|---|
| D015 | Retrieval storage | Use SQLite with FTS5 for lexical search and NumPy for dense-vector operations/storage support. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D016 | Embedding candidates | Benchmark `sentence-transformers/all-MiniLM-L6-v2` against `BAAI/bge-small-en-v1.5` using the same evaluation queries and relevance labels. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D017 | Chunking | Use heading-aware Markdown chunking with an approximately 400-token target; keep code blocks and tables atomic where practical. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D018 | Retrieval paths | Implement lexical and dense retrieval as independent paths initially. Add a fusion method only if benchmark evidence justifies it. | PROJECT-OWNER APPROVED; IMPLEMENTED WITHOUT FUSION |
| D019 | Retrieval eligibility | Use a centralized eligibility policy and enforce eligibility through mandatory database-level filtering before normal retrieval results are returned. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D020 | Retrieval metrics | Report precision@k, recall@k, MRR, and nDCG@k. Hit Rate@k is optional. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D021 | Relevance labels | Use document-level relevance judgments with a documented relevance rubric. | PROJECT-OWNER APPROVED; IMPLEMENTED |
| D022 | Task sequence | T08 corpus closure is a prerequisite for T09 implementation. Do not begin T09 implementation before T08 is accepted and closed. | PROJECT-OWNER APPROVED |

## T09 implementation record (verified 2026-12-31)

These are implementation facts verified in the T09 source, tests, and recorded artifacts; they do not represent additional project-owner approvals.

- **Parsing and chunking:** custom heading-aware Markdown block parsing; deterministic `\w+|[^\w\s]` token counting (not model-tokenizer counting); configuration ID `v1:target=400:regex_word_punct_v1`; no overlap. Fenced code blocks and contiguous pipe tables remain atomic, including oversized standalone chunks; oversized prose is split deterministically.
- **Embedding identity and storage:** MiniLM revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` and BGE revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`; both produce 384-dimensional vectors. Normalized little-endian float32 vectors are stored as SQLite BLOBs, keyed by chunk, model ID, model revision, and chunking configuration. The runtime keeps one real embedding model cached at a time and uses CPU.
- **Ingestion and FTS5:** full manifest/document preflight validation precedes database writes. Snapshot reconciliation, chunk updates, FTS5 synchronization, and optional embedding upserts run transactionally; unchanged records are retained, and removed corpus documents are reconciled. A failed reconciliation rolls back the previous snapshot. Corpus source documents and manifest are read-only inputs.
- **Eligibility:** only active `internal`, `external`, and `synthetic` categories are eligible. Explicit IDs `SYN-ADV-001` and `SYN-ADV-002` and source type `synthetic-adversarial` are excluded; inactive records and unknown categories fail closed. Trust level alone does not exclude other eligible synthetic documents, including low-trust sample services. Both lexical SQL and dense SQL apply database-level eligibility filters before ranking/limit.
- **API and ranking:** `GET /retrieval/models`, `POST /retrieval/lexical`, and `POST /retrieval/dense`; lexical retrieval uses FTS5 BM25 and dense retrieval uses NumPy cosine similarity. These are independent paths with no fusion. Dense ties sort by descending similarity then ascending chunk ID; lexical ordering is ascending BM25 then ascending chunk ID.
- **Evaluation:** dataset `backend/benchmarks/retrieval_v1.json`, version 1.1.0, has 40 queries, document-level grades 0–3, binary threshold 1, and K values 1, 3, 5. Unjudged documents are excluded from the judged ranking before metrics are calculated; judgment coverage and unjudged counts are reported separately. The dataset metadata states independent review for Q25–Q40 is not complete. No independent relevance assessment or inter-rater reliability is claimed.

The v1.1.0 recorded outputs are `backend/benchmark-results/minilm_results_v1_1_0.json` and `backend/benchmark-results/bge_results_v1_1_0.json`; both use corpus 0.1.0, dataset SHA-256 `e8aaea67a2b5a0ee4775918a5fd460ec93a911938344336293bf2f10eb18858b`, manifest hash `12d53fb593f67bdd099e8ab7ed5d1219dfec2291545c7e852b72ac7085ee6050`, and target 400. Each model has one recorded run. BGE has stronger dense ranking metrics in this single comparison; MiniLM has lower measured dense latency. This is not evidence of statistical significance or repeatability and does not establish a universally superior model. Lexical results were effectively identical between runs. Unversioned output files `minilm_results.json` and `bge_results.json` are historical dataset v1.0.0 evidence and must not be mixed into v1.1.0 comparisons.

No preferred model is established by these single runs. T09 does not implement answer generation or answer-level citation/refusal behaviour (T10/T11) or the broader evaluation harness (T13).
