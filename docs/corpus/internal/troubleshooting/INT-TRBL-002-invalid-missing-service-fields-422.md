---
doc_id: INT-TRBL-002
title: Invalid or Missing Service Fields (422)
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 0f42c2c69e66dc44086fd50aa85197c41ead7645f885bbbdc8293bf2cfe81ce5
last_verified_date: 2026-12-21
tags: [troubleshooting, service-catalog, validation, http-422, pydantic]
trust_level: high
status: "active"
---

# Invalid or Missing Service Fields (422)

## Symptom

A service create or update request returns HTTP `422 Unprocessable Entity`. The response may identify one or more fields that failed validation.

## Required fields

`ServiceCreate` requires:

- `name` — non-empty string, maximum 150 characters.
- `owner` — non-empty string, maximum 120 characters.
- `technology_stack` — non-empty string, maximum 200 characters.

`status` is a string with a default of `active` and a maximum length of 30 characters. Optional fields are `repository_url` and `documentation_url`, each with a maximum length of 500 characters.

Required text fields are stripped and rejected if blank. Do not send a string containing only spaces as a substitute for a value.

## URL handling

For `repository_url` and `documentation_url`:

- `null` remains `null`.
- A blank or whitespace-only value becomes `null`.
- A value with an explicit scheme must use HTTP or HTTPS and include a network location.
- Non-empty values without a URL scheme are permitted as local placeholders by the current schema.

The frontend only renders clickable links for HTTP/HTTPS URLs; local placeholders are displayed as text.

## Create and update semantics

- `POST /services` creates a record.
- `PUT /services/{service_id}` performs full replacement using the `ServiceUpdate` schema, which inherits the create-field validation.
- PUT therefore requires the required fields; it is not a partial update.

## Resolution checklist

1. Check that `name`, `owner`, and `technology_stack` are present.
2. Remove leading/trailing whitespace and ensure required values are not blank.
3. Check field lengths against the limits above.
4. For explicit URL schemes, use `http://` or `https://` and include a host.
5. For PUT, send the complete replacement representation, not only the changed field.
6. Read the response's validation details to identify the failing field.

## Evidence and boundaries

The field constraints and URL behavior are defined by the backend Pydantic schemas. The frontend also performs basic required-field checks, but backend validation remains authoritative.

This document does not claim that every non-schemed string is a publicly reachable URL. Local placeholders are permitted input values and are not necessarily clickable links.
