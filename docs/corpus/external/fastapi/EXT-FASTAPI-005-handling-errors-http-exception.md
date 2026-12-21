---
doc_id: EXT-FASTAPI-005
title: "FastAPI Error Handling and HTTPException"
category: external
source_type: official-docs
source_url: "https://fastapi.tiangolo.com/tutorial/handling-errors/"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "MIT (FastAPI project license; documentation page content is hosted in the project documentation repository)"
content_hash: 2e93ec6e0069a4596026b22e11df2293c2f33def74832d80569e204cfc6156c1
last_verified_date: 2026-12-21
tags: [external, official-documentation, fastapi]
trust_level: high
status: "active"
---

# Error Handling and HTTPException

FastAPI uses `HTTPException` to terminate a request and return an HTTP error response. Application code raises the exception rather than returning it. The exception carries a status code and a `detail` value that FastAPI serializes into the response.

The documentation demonstrates not-found handling and explains that custom exception handlers can change how errors are represented. It also distinguishes FastAPI's `HTTPException` from Starlette's class and discusses request-validation errors.

## Practical checks

- Use status codes that accurately describe the failure.
- Return concise, actionable error details without exposing sensitive implementation data.
- Test the status code and response body for each expected error path.
- Avoid leaking internal file paths, secrets, or tracebacks to clients.

Source: [Official FastAPI Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/).
