---
doc_id: INT-GP-003
title: "Generated FastAPI Project Structure"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 08109168305295d79bbd6409240229f223b9bfa37979ca217c56cd8ac41e7c84
last_verified_date: 2026-12-21
tags: [golden-path, generated-project, fastapi, structure]
trust_level: high
status: "active"
---

# Generated FastAPI Project Structure

## Current template output

The registered `fastapi-service` template creates the following eight files:

```text
<service-name>/
├── README.md
├── requirements.txt
├── Dockerfile
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── __init__.py
│   └── main.py
└── tests/
    └── test_health.py
```

## File responsibilities

| Path | Purpose |
|---|---|
| `README.md` | Service description, owner, template and Python version; setup, testing, endpoint and Docker instructions |
| `requirements.txt` | Pinned FastAPI, Uvicorn, HTTPX and pytest dependencies |
| `Dockerfile` | Python slim base image, working directory, dependency installation, application copy, exposed port and Uvicorn command |
| `.gitignore` | Excludes Python bytecode/cache, virtual environments, pytest cache and environment files; allows `.env.example` |
| `.github/workflows/ci.yml` | GitHub Actions workflow for pushes and pull requests targeting `main`; installs dependencies and runs pytest |
| `app/__init__.py` | Marks `app` as a Python package and includes a service-specific package docstring |
| `app/main.py` | Creates a FastAPI application and defines `GET /health` |
| `tests/test_health.py` | Uses FastAPI's `TestClient` to assert status 200 and the health response body |

## Health endpoint

The generated application sets `SERVICE_NAME` to the generated service slug. The FastAPI application title uses that value and its version is `0.1.0`.

`GET /health` returns:

```json
{
  "status": "ok",
  "service": "<service-name>"
}
```

The generated test asserts both the HTTP status and the exact JSON object, including the service name.

## Dependency pins

The generated `requirements.txt` currently contains:

- `fastapi==0.115.6`
- `uvicorn==0.34.0`
- `httpx==0.28.1`
- `pytest==8.3.4`

These are the versions embedded in the supplied template source. They should not be described as the latest available versions.

## Docker and CI behavior

The Dockerfile uses `python:<selected-version>-slim`, installs requirements, copies the `app` package, and starts Uvicorn on `0.0.0.0:8000`. The README labels Docker optional for local development and testing.

The workflow is named `CI`, runs on `ubuntu-latest`, checks out the repository, configures the selected Python version, installs requirements, and runs `python -m pytest -v`. Its configured push and pull-request branches are `main`.

## What this structure does not include

The generated template does not currently add a database, authentication, service-catalog integration, deployment configuration, observability stack, or application-specific business endpoints. Those capabilities must not be inferred from the presence of a basic FastAPI starter.
