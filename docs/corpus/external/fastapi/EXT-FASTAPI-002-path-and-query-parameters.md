---
doc_id: EXT-FASTAPI-002
title: "FastAPI Path and Query Parameters"
category: external
source_type: official-docs
source_url: "https://fastapi.tiangolo.com/tutorial/path-params/"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "MIT (FastAPI project license; documentation page content is hosted in the project documentation repository)"
content_hash: 56f6c0063ffe75c2463b3eb842c60ddcd111b2d2a7608293147b70222423f209
last_verified_date: 2026-12-21
tags: [external, official-documentation, fastapi]
trust_level: high
status: "active"
---

# Path and Query Parameters

A path parameter is a variable segment embedded in a route, for example `/items/{item_id}`. FastAPI passes the value to the path-operation function. Python type annotations can declare the expected type; for an integer parameter, FastAPI parses and validates the incoming value as an integer.

Query parameters are supplied after `?` in the URL. FastAPI identifies function parameters that are not part of the route path and are not declared as request-body models as query parameters, subject to its parameter declarations and defaults.

## Practical checks

- Use path parameters to identify a resource, such as a service ID.
- Use query parameters for optional filtering or selection criteria.
- Add type annotations and explicit constraints where they clarify the API contract.
- Test both valid values and invalid conversions.

Source: [Official FastAPI Path Parameters](https://fastapi.tiangolo.com/tutorial/path-params/).
