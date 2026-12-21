---
doc_id: INT-PLAT-002
title: "Service Catalog API Reference"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 18629547fbbf25ba2ba33189b9364d5fc4255c2ff06610b97cc0ac830db5b1e2
last_verified_date: 2026-12-21
tags:
  - service-catalog
  - api
  - fastapi
  - http
  - validation
trust_level: high
status: "active"
---

# Service Catalog API Reference

## Base behaviour

The service catalog router uses the `/services` prefix and the `Services` API tag. Database access is provided through the `get_db` dependency. Responses use the `ServiceRead` schema.

## Endpoints

| Method | Path | Purpose | Success status |
|---|---|---|---:|
| GET | `/services` | List all services | 200 |
| GET | `/services/{service_id}` | Retrieve one service by integer ID | 200 |
| POST | `/services` | Create a service | 201 |
| PUT | `/services/{service_id}` | Fully replace/update a service record | 200 |

There is no DELETE endpoint in the inspected router. The list endpoint has no pagination parameters and returns records ordered by ascending service ID.

## GET /services

Returns a JSON array of service records. An empty catalog returns an empty array. Records are ordered by `Service.id` ascending.

## GET /services/{service_id}

Returns the matching service. If the ID does not exist, the API returns HTTP 404 with detail:

`Service not found.`

## POST /services

Accepts a JSON object matching `ServiceCreate`. Required fields are `name`, `owner`, and `technology_stack`; `status` has a default of `active`. Optional URL fields are `repository_url` and `documentation_url`.

On success, the service is committed, refreshed, and returned with HTTP 201. If a service with the same name already exists, the API returns HTTP 409 with detail:

`A service with this name already exists.`

The router checks for duplicates before insertion and also catches a database uniqueness conflict, rolling back the session before returning the conflict response.

Invalid request data is rejected by FastAPI/Pydantic with HTTP 422.

## PUT /services/{service_id}

PUT uses `ServiceUpdate`, which inherits the full `ServiceCreate` field set. It is a full-record update, not a partial PATCH operation: the request must supply the required fields.

If the target ID does not exist, the API returns HTTP 404 with detail `Service not found.`. A name already used by another record returns HTTP 409 with detail `A service with this name already exists.`. A successful update returns HTTP 200 and the refreshed service record.

The update path applies every field from `model_dump()` to the existing record, then commits and refreshes it. An integrity conflict triggers rollback and HTTP 409.

## Validation and URL rules

Required string fields are stripped of surrounding whitespace and rejected if empty. Field length limits are:
- `name`: 1–150 characters
- `owner`: 1–120 characters
- `technology_stack`: 1–200 characters
- `status`: 1–30 characters

Optional URL fields have a maximum length of 500 characters. Blank optional values become `null`. If a value has a URL scheme, only HTTP and HTTPS are accepted and a network location must be present. Non-empty values without a URL scheme are permitted as local placeholders.

## Error summary

| Status | Meaning in this API |
|---:|---|
| 404 | Requested service ID does not exist |
| 409 | Service name conflicts with an existing record |
| 422 | Request body fails schema validation |

## Data and persistence

The application uses SQLite through SQLAlchemy. The default database URL is `sqlite:///./devportal.db`. The database dependency yields a session and closes it after request handling. `init_db()` imports model definitions and creates tables through SQLAlchemy metadata.

## Important limitations

- No DELETE route is implemented.
- No pagination is implemented.
- Duplicate-name checking uses ordinary database/string equality; the inspected code does not implement case-insensitive normalization.
- The endpoint does not provide a partial-update PATCH operation.

## Source basis

- `backend/app/routers/services.py`
- `backend/app/schemas.py`
- `backend/app/database.py`
- `backend/app/main.py`
- `backend/tests/test_services_api.py`
