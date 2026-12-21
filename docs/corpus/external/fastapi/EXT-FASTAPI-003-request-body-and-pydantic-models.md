---
doc_id: EXT-FASTAPI-003
title: "FastAPI Request Bodies and Pydantic Models"
category: external
source_type: official-docs
source_url: "https://fastapi.tiangolo.com/tutorial/body/"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "MIT (FastAPI project license; documentation page content is hosted in the project documentation repository)"
content_hash: f2532f006d0b94115b8377a08416680a03a2a37d75bf5910aefcee7df7284841
last_verified_date: 2026-12-21
tags: [external, official-documentation, fastapi]
trust_level: high
status: "active"
---

# Request Bodies and Pydantic Models

A request body carries data sent by a client, commonly with POST or PUT. In FastAPI, a Pydantic model used as a function parameter is interpreted as request-body data. The model's field declarations provide a structured schema for parsing and validation.

A route can combine body data with path and query parameters. FastAPI determines the source of each parameter from the route declaration, type information, and parameter helpers.

## Practical checks

- Define a Pydantic model for structured input rather than accepting an unvalidated dictionary.
- Distinguish required fields from optional fields and defaults.
- Test missing fields, incorrect types, boundary lengths, and invalid values.
- Remember that the project's own schemas define its actual constraints; this tutorial does not define DevPortal AI's field rules.

Source: [Official FastAPI Request Body](https://fastapi.tiangolo.com/tutorial/body/).
