---
doc_id: INT-GP-001
title: "Golden-Path Generator Overview"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 685b155843d568fd3942d2fc8d4ef9bb294da6027769e5be4b99cc0ebf8980bc
last_verified_date: 2026-12-21
tags: [golden-path, generator, template, fastapi]
trust_level: high
status: "active"
---

# Golden-Path Generator Overview

## Purpose

The golden-path generator creates a new service project from a registered, deterministic project template. The currently registered template is `fastapi-service`, described as a FastAPI microservice starter with a health endpoint, an automated test, a Dockerfile, pinned requirements, a README, and a GitHub Actions CI workflow.

The generator is implemented in `backend/app/generator.py`. The HTTP interface is implemented in `backend/app/routers/templates.py`.

## Registered template

| Property | Current value |
|---|---|
| Template ID | `fastapi-service` |
| Display name | FastAPI Service |
| Supported Python versions | `3.11`, `3.12` |
| Default Python version | `3.12` |
| Generated files | 8 |

Only `fastapi-service` is registered in the current template registry. Do not imply that other template IDs are available.

## Generation inputs

The generation function accepts:

- `output_base`: the configured output directory.
- `service_name`: a lowercase service slug.
- `owner`: a non-empty owner label, up to 120 characters.
- `template_id`: defaults to `fastapi-service`.
- `description`: optional, up to 300 characters; a default description is supplied when blank.
- `python_version`: defaults to `3.12` and must be in the allowlist.

Owner and description line breaks are normalized to spaces. The service name is trimmed and validated rather than silently converted to a different slug.

## Generated project contents

The template produces the eight paths below:

1. `README.md`
2. `requirements.txt`
3. `Dockerfile`
4. `.gitignore`
5. `.github/workflows/ci.yml`
6. `app/__init__.py`
7. `app/main.py`
8. `tests/test_health.py`

The generated FastAPI application exposes `GET /health`, returning a JSON object with `status: "ok"` and the generated service name. The generated test checks the HTTP 200 response and the exact JSON body.

The requirements template pins FastAPI, Uvicorn, HTTPX, and pytest. The README includes setup, testing, API endpoint, and Docker sections. Docker is described as optional for local development and testing.

## Determinism

The file templates are rendered from a fixed set of inputs and written in a fixed required-file order. With identical validated inputs and the same template version, the rendered file contents are deterministic. The generator does not create a database record and does not automatically register the generated project in the service catalog.

## Validation after generation

After writing the files, the generator runs `validate_generated_project`. The validation checks required files, Python syntax, README sections, Dockerfile directives, CI markers, and pinned dependencies. It parses Python source with `ast.parse`; it does not execute the generated application or run the generated pytest suite.

A generation request is treated as successful only when this validation report is valid. If post-generation validation fails, the generator raises an error and attempts to remove the newly created target directory.

## Operational boundary

The generator is a local project-scaffolding feature. Its generated-project directory is configured by the templates router. The current implementation does not provide arbitrary output paths through the HTTP request, database registration, Git initialization, remote repository creation, or deployment.

## Source basis

This document describes the implementation in `backend/app/generator.py` and `backend/app/routers/templates.py` as supplied for corpus preparation. It is an internal implementation reference, not a claim that generated projects are production-ready.
