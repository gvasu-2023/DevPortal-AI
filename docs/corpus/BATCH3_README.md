# T08 Batch 3 — Golden Paths and Scorecards

This batch adds eight internal corpus documents derived from the implementation source files supplied for corpus preparation on 2026-12-21.

## Included documents

### Golden paths
- `internal/golden-paths/INT-GP-001-generator-overview.md`
- `internal/golden-paths/INT-GP-002-golden-path-api-reference.md`
- `internal/golden-paths/INT-GP-003-generated-project-structure.md`
- `internal/golden-paths/INT-GP-004-generator-validation-and-safety.md`

### Scorecards
- `internal/scorecards/INT-SC-001-scorecard-engine-overview.md`
- `internal/scorecards/INT-SC-002-scorecard-readme-tests-dockerfile.md`
- `internal/scorecards/INT-SC-003-scorecard-ci-and-dependencies.md`
- `internal/scorecards/INT-SC-004-basic-secret-hygiene-and-limitations.md`

## Source basis

The documents describe the supplied contents of:
- `backend/app/generator.py`
- `backend/app/routers/templates.py`
- `backend/app/scorecard.py`
- `backend/app/routers/scorecards.py`

They do not claim to have inspected additional repository files or executed the application. Descriptions of runtime behavior are limited to what is directly supported by the supplied implementation.

## Installation

Extract the ZIP into the repository root, preserving the `docs/corpus/` paths. The files should be added alongside the existing Batch 1 and Batch 2 corpus files.

## Integrity

Each document includes YAML frontmatter and a SHA-256 hash of its Markdown body. Hash calculation uses UTF-8 encoding and LF-normalized line endings; the frontmatter itself is excluded.
