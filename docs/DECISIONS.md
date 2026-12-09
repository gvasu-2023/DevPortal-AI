# DevPortal AI — Decision Register

**Status:** Initial proposals; pending project-owner/guide approval  
**Last updated:** 9 December 2026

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
