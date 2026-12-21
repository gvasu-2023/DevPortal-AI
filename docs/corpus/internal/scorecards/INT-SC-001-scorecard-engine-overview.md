---
doc_id: INT-SC-001
title: "Engineering Scorecard Engine Overview"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 28b6ec076698212571ddb29cfd12d7742c17d4ead6c24ac72a255fd8c96d0c09
last_verified_date: 2026-12-21
tags: [scorecard, engineering, aggregate, checks]
trust_level: high
status: "active"
---

# Engineering Scorecard Engine Overview

## Purpose

The engineering scorecard runs a fixed set of deterministic baseline checks against a previously generated project. It reports each check as pass or fail with a concise reason and computes a simple aggregate count.

The implementation is in `backend/app/scorecard.py`; the HTTP routes are in `backend/app/routers/scorecards.py`.

## Check catalogue

The current scorecard contains six checks:

| Check ID | Display name | High-level purpose |
|---|---|---|
| `readme_present` | README Documentation | README exists, is non-empty and includes required sections |
| `tests_present` | Automated Tests | `tests/` contains a parseable Python test module defining a test function |
| `dockerfile_present` | Dockerfile Configuration | Dockerfile exists, is non-empty and has an active `FROM` instruction |
| `ci_workflow_present` | CI Workflow | A non-empty workflow YAML file has active `on:` and `jobs:` markers |
| `dependency_manifest_present` | Dependency Manifest | `requirements.txt` contains one or more strictly pinned `==` dependency entries |
| `basic_secret_hygiene` | Basic Secret Hygiene | A non-destructive scan finds no configured high-confidence secret patterns and is complete |

The check catalogue is returned by `list_scorecard_checks()` and exposed by `GET /scorecards/checks`.

## Aggregate result

`evaluate_project()` executes all six checks and returns:

- `project_name`
- `passed_count`
- `total_count` (six in the current implementation)
- `all_passed`
- `checks`
- `disclaimer`

`passed_count` is the number of checks whose `passed` value is true. `all_passed` is true only when every check passes. The engine does not calculate a weighted score or percentage grade.

The disclaimer is: **“Automated baseline checks only; not a comprehensive security audit.”**

## Evaluation target

The API accepts a service name, not a filesystem path. It validates the service slug and resolves the corresponding project under the configured generated-project output directory. It does not accept arbitrary user-supplied paths.

## Interpretation

A passing scorecard means the project satisfies the six implemented baseline rules. It does not certify software quality, runtime correctness, secure design, dependency vulnerability status, Docker build success, or successful execution of a remote CI workflow. The secret-hygiene check is heuristic and must not be represented as a security audit.
