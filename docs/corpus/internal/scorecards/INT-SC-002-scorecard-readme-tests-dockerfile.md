---
doc_id: INT-SC-002
title: "Scorecard Checks: README, Tests and Dockerfile"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 0c1afc36d480ba7c392a52a6a0caff7e209c09fa7918870cf22b149a1fa22105
last_verified_date: 2026-12-21
tags: [scorecard, readme, tests, dockerfile]
trust_level: high
status: "active"
---

# Scorecard Checks: README, Tests and Dockerfile

This document describes three deterministic checks implemented by the engineering scorecard.

## `readme_present` — README Documentation

**Pass conditions:**

- `README.md` exists as a regular file and is not a symbolic link.
- It can be read as UTF-8 text.
- It contains non-whitespace content.
- It contains all four required headings:
  - `## Setup`
  - `## Testing`
  - `## API Endpoints`
  - `## Docker`

The check searches for the required heading strings in the file text. It does not assess whether the instructions are accurate, complete, or well written.

**Typical failure reasons:** missing README, unreadable text, empty file, or missing required sections.

## `tests_present` — Automated Tests

**Pass conditions:**

- A real `tests/` directory exists and is not a symbolic link.
- It contains at least one candidate Python test module named `test_*.py` or `*_test.py`.
- Candidate files are regular non-symlink files.
- Candidate paths exclude `.venv`, `venv`, `__pycache__`, `.git`, and `.pytest_cache` directories.
- Candidate source files can be decoded as UTF-8 and parsed by `ast.parse`.
- At least one pytest-style test function is detected.

The check counts module-level functions named according to `test_*` and test methods named `test_*` inside classes whose names begin with `Test`. It does not count nested helper functions as collected tests.

**Important limitation:** this is static source inspection. The scorecard does not execute pytest and does not establish that tests pass.

**Typical failure reasons:** missing tests directory, no candidate test module, syntax error, or no qualifying test function.

## `dockerfile_present` — Dockerfile Configuration

**Pass conditions:**

- `Dockerfile` exists as a regular non-symlink file.
- It can be read as UTF-8 text.
- It is not empty.
- It contains an active `FROM` instruction matching a line that begins (optionally after whitespace) with `FROM` followed by a non-whitespace token, case-insensitively.
- Comment-only lines do not satisfy the `FROM` requirement.

The check does not parse the complete Dockerfile grammar, build an image, inspect image vulnerabilities, or test container startup.

**Typical failure reasons:** missing Dockerfile, unreadable text, empty file, or no active `FROM` instruction.
