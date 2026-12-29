# DevPortal AI — Project Specification

**Status:** Draft baseline for guide review  
**Version:** 0.1  
**Last updated:** 9 December 2026

## 1. Title
Evaluating Grounded LLM Assistance in a Self-Service Internal Developer Platform: A Controlled Study of Developer Onboarding Efficiency, Configuration Correctness, and Developer Experience.

## 2. Domain
Artificial Intelligence and Machine Learning; Large Language Models; Retrieval-Augmented Generation; Platform Engineering; Software Engineering.

## 3. Problem statement
Internal Developer Platforms can standardise service discovery, project creation, and engineering practices. However, developers may still spend time locating and interpreting documentation and resolving configuration questions. A documentation-grounded LLM assistant may reduce this friction, but its incremental benefit over a conventional IDP must be measured rather than assumed. It must also be assessed for unsupported answers, citation errors, inappropriate refusals, and indirect prompt-injection risks.

## 4. Aim
To design and implement a self-service Internal Developer Platform integrated with a documentation-grounded, source-cited Large Language Model assistant, and experimentally evaluate whether the assistant improves developer onboarding efficiency, configuration correctness, and perceived developer experience compared with a conventional IDP without AI assistance.

## 5. Five-line project description
1. This project develops a self-service Internal Developer Platform that simplifies common developer onboarding and service configuration tasks.
2. The platform provides a service catalog, validated golden-path templates, and automated engineering scorecards.
3. A Retrieval-Augmented Generation assistant retrieves relevant information from an approved documentation corpus and generates evidence-grounded responses with source citations.
4. The assistant incorporates evidence-based refusal behaviour and basic protection against indirect prompt injection and unsupported answers.
5. A controlled evaluation compares documentation-only, conventional IDP, and AI-assisted IDP workflows using task completion time, configuration correctness, errors, usability, and RAG evaluation metrics.

## 6. Research question
Does adding a documentation-grounded, cited, and refusal-capable LLM assistant to a conventional self-service IDP measurably improve developer onboarding efficiency, configuration correctness, and perceived developer experience?

## 7. Research contribution and novelty boundary
The intended contribution is a controlled empirical evaluation that isolates the incremental effect of grounded, cited, refusal-capable LLM assistance over a conventional IDP. The project must not claim to be the first AI-enabled IDP or imply that no commercial platform has AI capabilities. The software is the experimental vehicle; the evaluation is the research contribution.

## 8. Objectives
1. Design a self-service IDP with a service catalog.
2. Implement validated golden-path project generation.
3. Implement automated scorecards for basic engineering standards.
4. Build a documentation-grounded RAG assistant with source citations.
5. Implement evidence-based refusal and basic indirect prompt-injection tests.
6. Compare three developer workflows in a controlled evaluation.
7. Analyse the collected results and prepare a reproducible research manuscript.

## 9. Experimental conditions
- **A — Documentation-only:** participants use the provided documentation without the IDP.
- **B — Conventional IDP:** participants use the service catalog, golden paths, and scorecards; AI assistance is disabled.
- **C — AI-assisted IDP:** same as B, with the grounded RAG assistant enabled.

The primary comparison is B versus C. A is a documentation-only baseline. Candidate design for guide review: a three-condition Latin-square/counterbalanced design for 18 participants, with six condition orders and three participants per order. This requires three distinct but equivalent task variants. The design is not approved yet; the guide must confirm feasibility. Carryover, learning effects, task equivalence, and order effects must be addressed. Do not recruit or collect participant data before guide and institutional approval.

## 10. MVP functional scope
### 10.1 Service catalog
- 5–10 sample services.
- Fields: service name, owner, repository URL (sample/local placeholder permitted), technology stack, status, and documentation link.
- List and detail views; basic create/update operations if time permits.

### 10.2 Golden-path generator
- Initially deliver one complete validated template.
- Candidate template: FastAPI service with a README, Dockerfile, and CI workflow.
- Add a second template only after the first passes end-to-end tests and schedule capacity remains.
- Generated files must be deterministic and validated.

### 10.3 Engineering scorecards
Implement 4–6 checks, selected from:
- README present and contains required sections.
- Automated tests present.
- Dockerfile present.
- CI workflow present.
- Dependency manifest present.
- Basic secret/dependency hygiene check using safe, non-destructive tooling.
Checks must report pass/fail and a concise reason. Do not imply a full security audit.

### 10.4 Documentation corpus and RAG
- Consume the frozen T08 documentation corpus (version 0.1.0; 38 curated Markdown documents) without modifying its documents or manifest.
- Implement reproducible ingestion, Markdown parsing, heading-aware chunking, embeddings, lexical/dense indexing, retrieval, and source-metadata preservation.
- Use heading-aware chunks with an approximately 400-token target; keep code blocks and tables atomic where practical. Tokenizer-based counting and any overlap strategy remain implementation details to be resolved and evaluated.
- Use SQLite + FTS5 for lexical retrieval and NumPy for dense-vector operations/storage support.
- Benchmark `sentence-transformers/all-MiniLM-L6-v2` against `BAAI/bge-small-en-v1.5` using the same query set and document-level relevance labels.
- Keep lexical and dense retrieval as independent paths initially. Add retrieval fusion only if benchmark evidence justifies it.
- Derive retrieval eligibility from existing corpus metadata through a centralized policy and enforce it using mandatory database-level filtering before returning normal retrieval results.
- `SYN-ADV-001` and `SYN-ADV-002` are reserved for controlled adversarial/security evaluation and must be excluded from normal lexical and dense retrieval. Regression tests must verify this exclusion.
- Preserve stable document identifiers, source metadata, heading/section context, provenance, and corpus-version information in ingested records/chunks as applicable.
- Evaluate retrieval using precision@k, recall@k, MRR, and nDCG@k; Hit Rate@k is optional. Use document-level relevance judgments and a documented rubric.
- Answers must cite retrieved document names/sections (answer generation and citation behaviour are implemented in later tasks).
- Refusal when evidence is insufficient and protection against indirect prompt injection are handled in later tasks.
- Retrieved text is untrusted data and must never override system/developer instructions.

### 10.5 Experiment mode
- Conditions A, B, and C.
- Task/session identifier using pseudonymous participant codes.
- Task start/end timing and completion status.
- Error count or predefined error events.
- Export records to CSV.
- Do not store participant names, emails, or unnecessary personal information.

### 10.6 Evaluation harness
- Target 40–60 questions.
- Author evaluation questions in a separate pass after the documentation corpus is frozen; record the corpus author/editor and evaluation-question author/editor to reduce circularity and bias.
- Include answerable, unanswerable, citation-sensitive, and indirect prompt-injection cases.
- Report retrieval precision@k, recall@k, and MRR where gold relevance labels are available.
- Report answer correctness, groundedness, citation correctness, appropriate refusal, false refusal, and security-test outcomes.

## 11. Evaluation measures
### Developer workflow
- Task completion time.
- Configuration correctness.
- Error count.
- System Usability Scale (SUS), subject to guide approval.

### RAG and safety
- Retrieval: precision@k, recall@k, MRR, and nDCG@k; Hit Rate@k is optional. Use document-level relevance labels and a documented rubric.
- Answer correctness.
- Groundedness.
- Citation correctness.
- Appropriate refusal rate.
- False refusal rate.
- Resistance to defined indirect prompt-injection test cases.

Define operational scoring rubrics and denominators before data collection. Do not combine unlike metrics into an unexplained single score.

## 12. Participants and study design
- Planning target: approximately 15–18 participants.
- This is an exploratory study; avoid claims of statistical conclusiveness.
- Final sample size, recruitment, consent, study design, task order, exclusion rules, and data retention must be approved by the guide and applicable institutional process before collecting participant data.
- Use anonymised participant IDs.
- Do not collect real company secrets or sensitive participant data.

## 13. Technical baseline
- OS: Windows 11.
- Python: 3.12 target.
- Backend: FastAPI.
- Database: SQLite with SQLAlchemy.
- Retrieval storage: SQLite + FTS5 for lexical search and NumPy for dense-vector operations/storage support.
- Embeddings: benchmark `sentence-transformers/all-MiniLM-L6-v2` against `BAAI/bge-small-en-v1.5`; pin exact model revisions after benchmarking.
- LLM: benchmark a local Ollama model by 16 December 2026; if latency or memory use is unacceptable, assess a free-tier API fallback and document its availability, privacy terms, and rate limits before deciding.
- Frontend: plain HTML/CSS/JavaScript for the initial MVP; reconsider React only if a clear requirement emerges.
- Testing: pytest and API-level tests.
- Version control: Git/GitHub.
- Containerisation: Docker with WSL2 where needed.
- Kubernetes and multi-agent workflows are out of scope.

Exact dependency versions must be pinned after compatibility testing and recorded in the repository.

## 14. Non-functional requirements
- Reproducible setup and evaluation.
- Clear separation between experimental conditions.
- Traceable source citations in RAG answers.
- No unsupported factual answers from the assistant.
- Safe handling of untrusted retrieved content.
- Centralized retrieval-eligibility policy enforced by mandatory database-level filtering; `SYN-ADV-001` and `SYN-ADV-002` must be excluded from normal retrieval and covered by regression tests.
- Reproducible, deterministic, and idempotent ingestion of the frozen corpus, preserving source metadata and corpus-version information.
- Local-first operation where practical.
- Clear logs and error messages.
- No secrets committed to Git.

## 15. Out of scope
- Kubernetes deployment.
- Production-grade enterprise SSO or multi-tenancy.
- Multi-agent orchestration.
- Advanced uncertainty calibration.
- Large-scale production deployment.
- Claims of generalisable causal effects from a small exploratory sample.

## 16. Delivery milestones
- **9–10 Dec 2026:** project foundation, specification, repository and architecture decisions.
- **11–22 Dec 2026:** MVP implementation sprint.
- **23 Dec 2026–14 Jan 2027:** RAG evaluation, hardening, study materials and pilot.
- **15–25 Jan 2027:** participant study, subject to approval, and analysis.
- **By 31 Jan 2027:** full manuscript draft and demo package.
- **February–April 2027:** review corrections, journal process, final report and presentation.

The journal review/acceptance timeline is external and cannot be guaranteed by this development plan.

## 17. Acceptance criteria for the overall MVP
- The service catalog can be demonstrated with sample records.
- At least one golden-path template generates a valid project.
- Scorecards execute and explain their results.
- RAG ingests the approved corpus and retrieves relevant chunks.
- Substantive assistant answers cite sources.
- Insufficient evidence triggers refusal or an explicit limitation.
- Defined prompt-injection tests are run and their outcomes documented.
- Experiment mode records task metrics without direct identifiers.
- Evaluation outputs can be exported and reproduced.
- A clean setup and demonstration procedure is documented.
