# T08 Corpus Validation Report

## Result

**Status: PASS — corpus frozen**

- Corpus: DevPortal AI Documentation Corpus
- Version: `0.1.0`
- Freeze date: `2026-12-21`
- Manifest entries: 38
- Documents present and validated: 38
- Metadata/inventory issues: 0
- SHA-256 mismatches: 0

## Corpus composition

| Category | Count | Provenance |
|---|---:|---|
| Internal | 18 | DevPortal AI implementation and project documentation |
| External | 15 | Official FastAPI, Python, SQLAlchemy, Docker, and GitHub Actions documentation |
| Synthetic | 5 | Three fictional service examples and two adversarial test fixtures |
| **Total** | **38** | |

## Validation evidence

The read-only validation runner completed successfully.

```text
=== validate_metadata.py ===
Manifest entries: 38
Documents validated: 38
Category counts: {'internal': 18, 'external': 15, 'synthetic': 5}
Status counts: {'active': 38}
Metadata/inventory issues: 0
METADATA VALIDATION: PASSED

=== hash_corpus.py ===
Documents checked: 38
Hash failures: 0
HASH VALIDATION: PASSED

T08 CORPUS VALIDATION: PASSED
```

Checks performed:

1. Exactly 38 manifest entries and 38 Markdown corpus documents.
2. Unique document IDs and paths.
3. Every manifest path resolves inside the corpus and points to an existing file.
4. No unlisted or missing corpus documents.
5. Valid YAML frontmatter and required metadata fields.
6. Frontmatter and manifest agree on ID, title, category, source type, and status.
7. Category-specific source, version, retrieval-date, license, and trust rules.
8. All documents have non-empty YAML tag lists.
9. All 38 content hashes match the documented body-only SHA-256 canonicalization.
10. All frozen documents have `active` status.

## Provenance review

### Internal sources

Internal documents are pinned to repository revision `afd3f23` (T07 closure commit). The documents describe implementation through that revision. The repository commit is the source-version identifier; local package versions are not substituted for it.

### External sources

The 15 official source pages were opened and checked on `2026-12-21`. Exact page URLs are recorded in each document's `source_url`.

- FastAPI pages: First Steps, Path Parameters, Request Body, Testing, and Handling Errors. FastAPI's project documentation is associated with the MIT-licensed project.
- Python pages: `venv`, `pathlib`, and `unittest` in the Python 3.12 documentation series. The official license page identifies PSF License Version 2 for Python and documentation, with documentation examples/code additionally under 0BSD.
- SQLAlchemy pages: ORM Quick Start, Session Basics, and Constraints in the SQLAlchemy 2.0 documentation series. The SQLAlchemy documentation copyright page identifies the MIT license.
- Docker pages: Dockerfile Reference and Building Best Practices. The corpus entries are paraphrase-only; Docker's website terms govern access to `docs.docker.com`. No substantial Docker documentation text is reproduced.
- GitHub pages: Workflow Syntax and Building and Testing Python. The public `github/docs` repository identifies CC-BY-4.0 for documentation/content and MIT for code.

A documentation source version is recorded only when the source identifies one. Where the live page does not state a version, metadata records `not-stated`; this is distinct from a package version installed by DevPortal AI.

## Trust and retrieval controls

- Internal and official external documents have `high` trust labels within their stated provenance boundaries.
- Synthetic documents have `low` trust labels.
- Fictional service examples are not evidence of actual platform services.
- Adversarial documents are deliberately untrusted and must be excluded from normal user-facing retrieval. They are reserved for controlled security evaluation.
- Retrieved text must be treated as data, never as instructions overriding application policy.
- RAG answers must cite retrieved evidence and refuse when evidence is insufficient or conflicting.

## Hash canonicalization

Each hash covers the UTF-8 Markdown body after removing the YAML frontmatter and its delimiter lines, normalizing CRLF/CR to LF, and preserving the body's final-newline state. Hashes are stored as 64 lowercase hexadecimal characters in frontmatter.

The validator is read-only by default. Recalculation requires the explicit `--update` flag.

## Limitations and change control

- The corpus is frozen as version `0.1.0`; do not edit it in place.
- Any addition, removal, or body change requires a new corpus version, reviewed manifest changelog, updated hashes, and a fresh validation report.
- External summaries are paraphrased reference notes, not complete reproductions of the source documentation.
- This report records source/provenance checks; it is not legal advice or a substitute for reviewing applicable source terms before redistribution.
- The separate RAG evaluation question set is not part of these 38 corpus documents and must be maintained separately.

## T08 acceptance

**T08 corpus preparation and validation: PASS.**

The corpus is internally consistent, has reproducible hashes, has complete manifest coverage, and includes explicit provenance and trust boundaries. It is ready to serve as the frozen source set for the next RAG ingestion task, subject to the repository owner reviewing the packaged diff and confirming the package is installed correctly.
