# T08 Batch 2 — Internal Platform Documents

This ZIP adds five internal Markdown documents under `docs/corpus/internal/platform/`.

## Included documents

- `INT-PLAT-001` — Platform overview
- `INT-PLAT-002` — Service Catalog API reference
- `INT-PLAT-003` — Service record fields and data model
- `INT-PLAT-004` — Frontend usage
- `INT-PLAT-005` — Experiment conditions A/B/C

## Installation

Extract the ZIP at the repository root. It adds files under `docs/corpus/internal/platform/` and does not replace existing files.

## Provenance and accuracy

The documents were authored from the implementation source and `docs/SPEC.md` supplied for review on 21 December 2026. The specification is marked as a draft baseline for guide review. The documents distinguish implemented functionality from planned requirements; in particular, experiment database models are not treated as proof of a complete experiment workflow.

Each Markdown file includes YAML frontmatter and a SHA-256 `content_hash` calculated over the document body after the frontmatter, with line endings normalized to LF. The manifest inventory remains in the previously installed corpus foundation batch and must be updated/validated in a later approved T08 step.

No source-code files or existing repository documents are modified by this batch.
