---
doc_id: INT-SC-003
title: "Scorecard Checks: CI Workflow and Dependency Manifest"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 47b6dbcef0245906194133412f52044907f291d9039970331f5730df7139203e
last_verified_date: 2026-12-21
tags: [scorecard, github-actions, dependencies, ci]
trust_level: high
status: "active"
---

# Scorecard Checks: CI Workflow and Dependency Manifest

## `ci_workflow_present` — CI Workflow

**Pass conditions:**

- `.github/workflows/` exists as a directory and is not a symbolic link.
- It contains at least one regular, non-symlink `.yml` or `.yaml` file.
- At least one inspected workflow file is non-empty.
- The inspected non-empty workflow contains active `on:` and `jobs:` markers.
- Comment-only lines do not satisfy the markers.

The implementation checks workflow files directly inside `.github/workflows/`; it does not recursively search nested subdirectories. If a workflow file cannot be read as UTF-8, the check fails.

**Limitations:** the check is structural. It does not parse YAML, validate all GitHub Actions syntax, resolve action versions, execute a workflow, or verify a successful remote run. It also does not require a particular job name or a pytest command.

## `dependency_manifest_present` — Dependency Manifest

**Pass conditions:**

- `requirements.txt` exists as a regular non-symlink file.
- It can be read as UTF-8 text.
- After blank lines and comment portions are removed, at least one dependency entry remains.
- Every remaining entry matches the implementation's simple pinned requirement pattern:

```text
package-name==version
```

The accepted package-name and version character sets are deliberately limited by a regular expression. The check rejects unpinned or malformed entries and reports the offending entry text in its reason.

**Limitations:** this is not a full parser for pip requirements syntax. It does not resolve dependencies, verify that versions exist, inspect transitive dependencies, evaluate environment markers, or assess vulnerabilities. Requirements files using other valid pip syntax may fail this simplified check.

## Interpretation

These checks provide quick, deterministic structural feedback. A passing result should not be interpreted as proof that a CI workflow will run or that dependencies can be installed together in a clean environment.
