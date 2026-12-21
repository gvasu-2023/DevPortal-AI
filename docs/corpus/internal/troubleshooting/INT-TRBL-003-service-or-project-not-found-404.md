---
doc_id: INT-TRBL-003
title: Service or Generated Project Not Found (404)
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 08bb21cfec9c8e829ccf576e3ba0bea3b3397bc6dd8ea84ae5b040e926b2769b
last_verified_date: 2026-12-21
tags: [troubleshooting, http-404, service-catalog, generator, scorecard]
trust_level: high
status: "active"
---

# Service or Generated Project Not Found (404)

HTTP `404 Not Found` is used by more than one DevPortal AI operation. Identify the endpoint before diagnosing the missing resource.

## Service catalog

`GET /services/{service_id}` returns 404 when the requested service record does not exist. The response detail is:

`Service not found.`

`PUT /services/{service_id}` also returns 404 when the target service record does not exist.

Resolution: confirm the numeric service ID from the current catalog response and retry with an existing ID.

## Golden-path generator

`POST /templates/generate` returns 404 when the requested template identifier is not registered. The current registered template is `fastapi-service`.

Resolution: call `GET /templates`, copy the exact registered template identifier, and retry. A 404 here means the template was not found; it does not mean a generated project is missing.

## Scorecard engine

`POST /scorecards/evaluate` returns 404 when the requested generated project directory is not present under the configured generated-project directory.

Resolution: confirm the project slug and verify that generation completed. The scorecard endpoint accepts a validated slug; it does not accept an arbitrary filesystem path.

## Diagnostic table

| Operation | Missing resource | Meaning |
|---|---|---|
| `GET /services/{service_id}` | Service record | No service has that ID |
| `PUT /services/{service_id}` | Service record | Update target does not exist |
| `POST /templates/generate` | Template identifier | Template is not registered |
| `POST /scorecards/evaluate` | Generated project | Project directory is absent |

## Important distinction

Do not treat all 404 responses as the same failure. A service ID, template identifier, and generated-project slug refer to different resource types and are resolved by different parts of the application.
