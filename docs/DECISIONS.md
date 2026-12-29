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
| D010 | Retrieval store | Chroma, subject to environment compatibility | PROPOSED |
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

The following decisions were explicitly approved by the project owner on 29 December 2026. They establish the T09 design baseline; implementation details listed below remain open.

| ID | Topic | Approved decision | Status |
|---|---|---|---|
| D015 | Retrieval storage | Use SQLite with FTS5 for lexical search and NumPy for dense-vector operations/storage support. | PROJECT-OWNER APPROVED |
| D016 | Embedding candidates | Benchmark `sentence-transformers/all-MiniLM-L6-v2` against `BAAI/bge-small-en-v1.5` using the same evaluation queries and relevance labels. | PROJECT-OWNER APPROVED |
| D017 | Chunking | Use heading-aware Markdown chunking with an approximately 400-token target; keep code blocks and tables atomic where practical. | PROJECT-OWNER APPROVED |
| D018 | Retrieval paths | Implement lexical and dense retrieval as independent paths initially. Add a fusion method only if benchmark evidence justifies it. | PROJECT-OWNER APPROVED |
| D019 | Retrieval eligibility | Use a centralized eligibility policy and enforce eligibility through mandatory database-level filtering before normal retrieval results are returned. | PROJECT-OWNER APPROVED |
| D020 | Retrieval metrics | Report precision@k, recall@k, MRR, and nDCG@k. Hit Rate@k is optional. | PROJECT-OWNER APPROVED |
| D021 | Relevance labels | Use document-level relevance judgments with a documented relevance rubric. | PROJECT-OWNER APPROVED |
| D022 | Task sequence | T08 corpus closure is a prerequisite for T09 implementation. Do not begin T09 implementation before T08 is accepted and closed. | PROJECT-OWNER APPROVED |

## Unresolved T09 implementation decisions

The approved baseline does not settle the following implementation details. Resolve and record them before or during the relevant T09 implementation work, without changing the approved architecture:

1. Markdown parser/library and its pinned version.
2. Tokenizer-based token counting and whether/how much chunk overlap is needed.
3. Exact embedding model revisions and reproducible model download/cache procedure.
4. Dense-vector representation and SQLite persistence format.
5. FTS5 index synchronization, update, and transaction strategy.
6. Mapping from the frozen corpus metadata to the centralized database retrieval-eligibility policy.
7. Ranking tie-break rules and duplicate/near-duplicate result handling.
8. Evaluation values of k and the operational relevance-grading rubric.
9. Embedding benchmark selection criteria, including quality/latency/memory trade-offs and any acceptance thresholds.
10. Deterministic rebuild, idempotent ingestion, and corpus-version/change handling.

The frozen T08 corpus remains unchanged. Do not add manifest fields, rewrite corpus documents, or recompute corpus hashes as part of T09 documentation preparation. Eligibility must be derived from the existing corpus metadata and enforced by the retrieval database query; the exact mapping and schema remain implementation decisions.

T09 is limited to ingestion, indexing, retrieval, and retrieval evaluation. LLM answer generation and answer-level citation/refusal behaviour belong to T10/T11, and the full evaluation harness belongs to T13.
