---
doc_id: INT-TRBL-001
title: Duplicate Service Name (409 Conflict)
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 1d3f1e0efcf5049e64575b06ae2f43dc87f6d1162d2b9d342936b4721e489954
last_verified_date: 2026-12-21
tags: [troubleshooting, service-catalog, api, http-409, duplicate]
trust_level: high
status: "active"
---

# Duplicate Service Name (409 Conflict)

## Symptom

Creating a service, or updating a service to use a name already assigned to another service, returns HTTP `409 Conflict`.

The service API returns the detail message:

> A service with this name already exists.

## Why it happens

The `Service` database model declares `name` as unique. The service router checks for an existing name before writing and also handles a database `IntegrityError` as a conflict. The second safeguard covers a uniqueness conflict raised by the database during the write.

The uniqueness rule is exact database uniqueness. The implementation does not establish case-insensitive or whitespace-normalized duplicate detection beyond the input validation/normalization explicitly performed by the schema.

## Affected operations

- `POST /services`: create a new service.
- `PUT /services/{service_id}`: replace an existing service record.

A PUT is a full replacement operation, not a partial PATCH. When changing a service name, the requested name must not belong to another record.

## Resolution

1. Inspect the existing service catalog for the name.
2. Choose a distinct service name, or use the existing record rather than creating a duplicate.
3. For an update, confirm that the requested name is not used by a different service.
4. Retry the request with a valid, unique name.

Do not assume that changing only letter case will make a name unique; the implementation's behavior should be checked against the actual database collation and current code.

## Evidence and boundaries

- The API contract documents `409` for duplicate service names.
- The database model has a unique constraint on `Service.name`.
- The router handles both pre-check and integrity-conflict paths.

This document does not describe a delete endpoint; the current service API has no DELETE operation. It also does not claim that the catalog supports case-insensitive uniqueness.
