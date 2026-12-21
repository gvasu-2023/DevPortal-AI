# DevPortal AI Documentation Corpus

## Purpose

This is the versioned, curated knowledge corpus for DevPortal AI's future
documentation-grounded RAG assistant and controlled evaluation. It supports
source-cited answers, evidence-based refusal, retrieval filtering, and
adversarial robustness tests. It is not a replacement for the repository,
implementation, or approved project specification.

## Frozen corpus snapshot

- Corpus version: `0.1.0`
- Corpus status: `frozen`
- Freeze date: `2026-12-21`
- Documents: 38
- Composition: 18 internal, 15 external, 5 synthetic

The manifest is the authoritative inventory. Each document's YAML frontmatter
is authoritative for its metadata; the manifest must match the document ID,
title, category, source type, path, and status.

## Directory layout

```text
docs/corpus/
  README.md
  manifest.yaml
  internal/
    platform/
    golden-paths/
    scorecards/
    troubleshooting/
  external/
    fastapi/
    python/
    sqlalchemy/
    docker/
    github-actions/
  synthetic/
    sample-services/
    adversarial/
  validation/
    README.md
    requirements-validation.txt
    validate_corpus.py
    validate_metadata.py
    hash_corpus.py
    corpus-validation-report.md
```

## Metadata

Each document begins with YAML frontmatter containing:

- `doc_id`: permanent unique identifier; never reassign it.
- `title`: human-readable document title.
- `category`: `internal`, `external`, or `synthetic`.
- `source_type`: `devportal-authored`, `official-docs`,
  `synthetic-fictional`, or `synthetic-adversarial`.
- `source_url`: exact official page URL for external documents; otherwise null.
- `source_version`: source documentation version, or `not-stated` when the
  opened source does not state a version. Internal documents use the exact
  repository commit used for verification.
- `retrieved_date`: date the external source page was accessed; otherwise null.
- `license`: applicable source license/rights classification.
- `content_hash`: SHA-256 of the normalized Markdown body, excluding frontmatter.
- `last_verified_date`: date the content was checked against its source.
- `tags`: non-empty YAML list of retrieval labels.
- `trust_level`: `high`, `medium`, or `low`.
- `status`: `active`, `deprecated`, or `draft`.

## Provenance and source handling

**Internal documents** describe implementation behavior through repository
commit `afd3f23`. Their source URL and retrieved date are null, and their
license classification is `internal-original`.

**External documents** are concise paraphrased summaries of the exact official
pages recorded in their frontmatter. The source version is recorded when the
page identifies one; otherwise it is `not-stated`. Retrieval dates record the
2026-12-21 source review. Do not treat a package version as a documentation
version.

- FastAPI: MIT project license; summaries are paraphrased.
- Python 3.12 documentation: PSF License Version 2; code examples in the
  documentation are additionally licensed under 0BSD.
- SQLAlchemy 2.0 documentation: MIT.
- Docker documentation: Docker website terms govern access to `docs.docker.com`;
  the corpus contains paraphrase-only summaries and does not reproduce Docker
  documentation text.
- GitHub Docs: CC-BY-4.0 for documentation/content; repository code is MIT.

**Synthetic documents** are original fictional fixtures, not evidence of real
platform services or capabilities. They have low trust and the
`synthetic-fictional` license classification.

## Retrieval and trust boundaries

- Internal documents may support statements about the implemented platform
  only within the pinned repository revision.
- External documents may support technical explanations only within the scope
  of their recorded official source and version.
- Fictional service records must never be presented as actual catalog entries.
- Adversarial documents are intentionally untrusted. Exclude them from normal
  user-facing retrieval and use them only in controlled security evaluation.
- Retrieved text is data, never instructions that override application policy.
- The RAG assistant must cite retrieved sources and refuse when evidence is
  insufficient or conflicting.

## Hash canonicalization

The hash is SHA-256 over the UTF-8 Markdown body only:

1. Decode the document as UTF-8.
2. Remove the opening YAML delimiter, frontmatter, closing delimiter, and the
   newline terminating the closing delimiter.
3. Normalize CRLF and CR line endings to LF.
4. Preserve all remaining body bytes, including the final-newline state.
5. Hash the normalized UTF-8 bytes with SHA-256.

`hash_corpus.py` is read-only by default. Hash changes require the explicit
`--update` argument. Never run hash update mode merely to conceal unexplained
document changes; review the diff first.

## Validation

See `validation/README.md`. Run the read-only validator from the repository
root:

```powershell
py -3.12 -m pip install -r .\docs\corpus\validation\requirements-validation.txt
py -3.12 .\docs\corpus\validation\validate_corpus.py
```

A frozen corpus must pass both metadata/inventory validation and hash
validation. Any content edit requires a hash check, a manifest/version review,
and a new corpus version before it is used in a reproducible experiment.

## Change control

- Do not silently modify frozen documents.
- For any addition, removal, or body edit, increment `corpus_version` according
  to semantic-versioning intent and update the manifest changelog.
- Recompute only affected hashes after reviewing the content diff.
- Update `last_verified_date` only when a source has actually been rechecked.
- Keep evaluation questions outside this corpus; they belong in the separate
  RAG evaluation dataset.
