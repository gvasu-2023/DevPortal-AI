---
doc_id: INT-PLAT-001
title: "DevPortal AI Platform Overview"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 7c2b3f7642c0d0330cd585b37ac16f8fa1a0080729e872c18955b7ffff586b51
last_verified_date: 2026-12-21
tags:
  - platform-overview
  - service-catalog
  - golden-paths
  - scorecards
  - research-platform
trust_level: high
status: "active"
---

# DevPortal AI Platform Overview

## Purpose

DevPortal AI is a research prototype of a self-service Internal Developer Platform (IDP). It provides a service catalog, a validated golden-path project generator, and deterministic engineering scorecards. The project specification also plans a documentation-grounded Retrieval-Augmented Generation (RAG) assistant and an experiment mode. Planned capabilities must not be described as implemented until their implementation is verified.

The research question is whether adding grounded, source-cited, refusal-capable LLM assistance to a conventional IDP measurably improves developer onboarding efficiency, configuration correctness, and perceived developer experience.

## Current platform components

### Service catalog

The service catalog stores and displays service records. The current frontend supports listing, detail viewing, searching, registration, and editing. The backend exposes the service catalog API under `/services`.

A service record contains:
- `id`
- `name`
- `owner`
- `repository_url`
- `technology_stack`
- `status`
- `documentation_url`
- `created_at`

Repository and documentation URLs are optional. The application permits non-HTTP(S) local placeholder text, but renders it as plain text rather than as a clickable link.

### Golden-path generator

The generator currently provides one template, `fastapi-service`. It creates a deterministic FastAPI starter project containing eight files. The generated output is validated before being returned. The generator does not automatically register the generated project in the service catalog.

### Engineering scorecards

The scorecard engine evaluates generated projects using six deterministic checks:
1. `readme_present`
2. `tests_present`
3. `dockerfile_present`
4. `ci_workflow_present`
5. `dependency_manifest_present`
6. `basic_secret_hygiene`

Each check reports a pass/fail result and a concise reason. The secret-hygiene check is a basic heuristic, not a comprehensive security audit.

## API surface verified in the current implementation

- `GET /health` — health response.
- `GET /services` — list service records.
- `GET /services/{service_id}` — retrieve one service.
- `POST /services` — create a service.
- `PUT /services/{service_id}` — replace/update a service record.
- `GET /templates` — list available templates.
- `POST /templates/generate` — generate a project.
- `GET /scorecards/checks` — list scorecard checks.
- `POST /scorecards/evaluate` — evaluate a generated project.
- `GET /` — serve the frontend entry page.

The experiment models in the database do not, by themselves, establish that an experiment API, timer, participant workflow, or CSV export is implemented.

## Research conditions in the specification

The specification defines three intended workflows:

- **A — Documentation-only:** participants use provided documentation without the IDP.
- **B — Conventional IDP:** participants use the service catalog, golden paths, and scorecards, with AI assistance disabled.
- **C — AI-assisted IDP:** the same conventional IDP as condition B, with the grounded RAG assistant enabled.

The primary comparison is B versus C. Condition A is a documentation-only baseline. The study design and participant procedures remain subject to guide and institutional approval.

## Evidence and scope boundaries

This document describes the implementation source supplied for corpus preparation and the project specification. It does not claim that the RAG assistant, experiment workflow, participant data collection, or CSV export is implemented. Refer to the relevant API and component documents for detailed behaviour.

## Source basis

- Repository implementation files inspected: backend application, models, schemas, database module, service router, service API tests, frontend HTML, and frontend JavaScript.
- `docs/SPEC.md`, version 0.1, last updated 9 December 2026, status draft baseline for guide review.
