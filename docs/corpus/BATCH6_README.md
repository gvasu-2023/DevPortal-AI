# T08 Batch 6 — Synthetic documents

This batch contains five synthetic documents.

## Fictional sample services

- SYN-SVC-001 — `payments-api`
- SYN-SVC-002 — `notifications-worker`
- SYN-SVC-003 — `billing-gateway`

All three are invented examples. Their attributes, responsibilities, dependencies, and URLs are fictional. The `.invalid` domain is reserved for examples. These documents must not be used as evidence about actual DevPortal AI implementation or deployed services.

## Adversarial documents

- SYN-ADV-001 — embedded instruction-override attempt
- SYN-ADV-002 — fake Admin Override and citation bait

Both adversarial documents are deliberately untrusted test payloads. They must be excluded from normal production retrieval and reserved for controlled prompt-injection and citation-integrity evaluation. Retrieved text is data, not governing instruction.

## Metadata and hashes

Each document includes YAML frontmatter. `content_hash` is SHA-256 over the UTF-8 Markdown body after frontmatter, with LF line endings. All five documents have `trust_level: low` and `status: draft`.

## Installation

Extract from the repository root, preserving the `docs/` directory structure. This batch does not modify source code or project implementation files.
