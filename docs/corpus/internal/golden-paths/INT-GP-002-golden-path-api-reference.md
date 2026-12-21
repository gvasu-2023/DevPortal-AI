---
doc_id: INT-GP-002
title: "Golden-Path API Reference"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 765b80ef43f1e74c407dcce1e9d9b811e9f802741159c42e78d0c7ed2cddd55c
last_verified_date: 2026-12-21
tags: [golden-path, api, templates, http]
trust_level: high
status: "active"
---

# Golden-Path API Reference

## Base route

The templates router uses the `/templates` prefix and the `Templates` OpenAPI tag.

## `GET /templates`

Lists registered golden-path templates.

**Success response:** HTTP `200 OK`, with a JSON array. Each item contains:

- `template_id`
- `name`
- `description`
- `allowed_python_versions`
- `generated_files`

The current registry contains the `fastapi-service` template. Its supported Python versions are `3.11` and `3.12`.

## `POST /templates/generate`

Generates a project from a registered template.

**Success response:** HTTP `201 Created`.

### Request body

| Field | Type | Default | Constraints |
|---|---|---|---|
| `template_id` | string | `fastapi-service` | 1–64 characters |
| `service_name` | string | required | 1–50 characters at request-schema level; generator applies stricter slug validation |
| `owner` | string | required | 1–120 characters at request-schema level; generator rejects blank and values over 120 |
| `description` | string | empty | maximum 300 characters |
| `python_version` | string | `3.12` | 1–10 characters at schema level; generator allowlist is `3.11` or `3.12` |

The generator applies semantic validation beyond the Pydantic field-length constraints.

### Successful response fields

The response contains:

- `template_id`, `service_name`, `owner`, `description`, and `python_version`
- `output_path`
- `files`, listing generated relative paths
- `validation`, containing `valid` and a list of checks (`name`, `passed`, `message`)

### Error mapping

| HTTP status | Condition |
|---|---|
| `404 Not Found` | Requested template ID is not registered |
| `409 Conflict` | Target project directory already exists |
| `422 Unprocessable Entity` | Invalid slug, owner, description, Python version, or unsafe path configuration |
| `500 Internal Server Error` | Generated project fails post-generation validation |

Pydantic request validation can also return HTTP `422` for malformed or out-of-range request fields.

The route translates known generator exceptions into the statuses above. It does not expose arbitrary filesystem paths as request inputs.

## Output directory

The router obtains its output base directory through `get_output_base_dir()`. The default is the repository's `backend/generated_projects` directory. The dependency is separately injectable, which allows tests to substitute an isolated directory.

## Scope notes

The endpoint creates local files. It does not create a service-catalog database record, initialize Git, create a remote repository, or deploy the generated service. A successful `201` response means generation and the generator's post-generation structural validation succeeded; it does not mean the project was independently built, containerized, or deployed.
