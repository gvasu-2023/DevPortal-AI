---
doc_id: INT-PLAT-003
title: "Service Record Fields and Data Model"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 05649662d16a3088d7c3ae703d8721627b9a2105bd45accf51163263fba09661
last_verified_date: 2026-12-21
tags:
  - service-catalog
  - data-model
  - sqlalchemy
  - sqlite
  - pydantic
trust_level: high
status: "active"
---

# Service Record Fields and Data Model

## Service database model

The SQLAlchemy `Service` model maps to the service catalog table. Its fields are:

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | Integer, primary key, indexed | Database identifier |
| `name` | String(150), unique, not null, indexed | Service name |
| `owner` | String(120), not null | Responsible owner/team label |
| `repository_url` | String(500), nullable | Repository reference or local placeholder |
| `technology_stack` | String(200), not null | Technology stack description |
| `status` | String(30), not null, default `active` | Service lifecycle/status label |
| `documentation_url` | String(500), nullable | Documentation reference or local placeholder |
| `created_at` | timezone-aware DateTime, not null | Creation timestamp, defaulted using UTC |

The model's `utc_now()` helper returns `datetime.now(timezone.utc)` and is used as the creation-time default.

## Request and response schemas

### ServiceCreate

`ServiceCreate` defines the create request:
- `name`: 1–150 characters
- `owner`: 1–120 characters
- `repository_url`: optional, maximum 500 characters
- `technology_stack`: 1–200 characters
- `status`: defaults to `active`, maximum 30 characters
- `documentation_url`: optional, maximum 500 characters

The required text fields are stripped of surrounding whitespace and rejected if empty after stripping.

### ServiceUpdate

`ServiceUpdate` inherits from `ServiceCreate`. Consequently, PUT requests use the same field requirements and constraints as create requests. It is not a partial-update schema.

### ServiceRead

`ServiceRead` enables Pydantic attribute-based model reading (`from_attributes=True`) and exposes:
- `id`
- `name`
- `owner`
- `repository_url`
- `technology_stack`
- `status`
- `documentation_url`
- `created_at`

## Optional URL validation

For `repository_url` and `documentation_url`:
1. `None` remains `None`.
2. Surrounding whitespace is stripped.
3. A blank string is converted to `None`.
4. If a URL scheme is present, it must be HTTP or HTTPS and the parsed URL must include a network location.
5. A non-empty string without a scheme is allowed as a local placeholder.

The frontend applies a stricter display rule: it creates a clickable link only for valid HTTP or HTTPS URLs. Other non-empty values are displayed as text.

## Related experiment models

The database module imports model definitions before creating tables. The inspected model module also defines `ExperimentSession` and `TaskEvent`.

### ExperimentSession

- `id`: integer primary key and index.
- `participant_code`: string(64), not null, indexed.
- `condition`: string(1), not null, constrained to `A`, `B`, or `C`.
- `task_variant`: string(64), not null.
- `started_at`: UTC timestamp default, not null.
- `ended_at`: nullable timestamp.
- `completed`: Boolean, default false, not null.
- Relationship to `TaskEvent` uses `back_populates` and `cascade="all, delete-orphan"`.

### TaskEvent

- `id`: integer primary key and index.
- `session_id`: foreign key to `experiment_sessions.id`, with `ON DELETE CASCADE`, indexed.
- `event_type`: string(64), not null.
- `details`: nullable text.
- `occurred_at`: UTC timestamp default, not null.
- Relationship back to the associated session.

## Critical implementation boundary

These ORM models establish database structures only. Their presence does not prove that session creation endpoints, participant-facing experiment screens, task timers, event-capture workflows, or CSV export have been implemented. The project specification lists those as experiment-mode requirements; implementation must be verified separately.

## Source basis

- `backend/app/models.py`
- `backend/app/schemas.py`
- `backend/app/database.py`
