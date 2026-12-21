---
doc_id: INT-PLAT-005
title: "Experiment Conditions A, B, and C"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 99d1b1921a3290f0762fcdbecdade809c7f3c30cd3e7780bbd038fcc6ac60070
last_verified_date: 2026-12-21
tags:
  - experiment-design
  - condition-a
  - condition-b
  - condition-c
  - controlled-study
trust_level: high
status: "active"
---

# Experiment Conditions A, B, and C

## Research purpose

The study asks whether adding a documentation-grounded, cited, and refusal-capable LLM assistant to a conventional self-service Internal Developer Platform measurably improves developer onboarding efficiency, configuration correctness, and perceived developer experience.

The intended research contribution is a controlled empirical evaluation of the incremental effect of grounded LLM assistance over a conventional IDP. The project must not claim to be the first AI-enabled IDP or imply that commercial platforms lack AI capabilities.

## The three conditions

### Condition A — Documentation-only

Participants use the provided documentation without using the IDP.

This is the documentation-only baseline. It provides a comparison against workflows that include the platform interface.

### Condition B — Conventional IDP

Participants use the conventional IDP capabilities:
- Service catalog
- Golden-path project generation
- Engineering scorecards

AI assistance is disabled in this condition.

### Condition C — AI-assisted IDP

Participants use the same conventional IDP capabilities as condition B, with the grounded RAG assistant enabled.

The assistant is intended to retrieve information from the approved documentation corpus, generate evidence-grounded responses, cite source documents/sections, and refuse when retrieved evidence is insufficient. Retrieved content is untrusted and must not override higher-priority instructions.

## Comparisons

The primary comparison is **B versus C** because these conditions differ by the availability of the AI assistant while retaining the same conventional IDP capabilities.

Condition A is a documentation-only baseline. It is not the primary comparison for isolating the incremental effect of AI assistance.

## Candidate study design — not approved

The project specification proposes a candidate three-condition Latin-square/counterbalanced design for 18 participants:
- Six condition orders.
- Three participants per order.
- Three distinct but equivalent task variants.

This is a proposal for guide review, not an approved protocol. The specification explicitly identifies carryover, learning effects, task equivalence, and order effects as issues to address. The guide must confirm feasibility.

The specification gives a planning target of approximately 15–18 participants and characterises the study as exploratory. It cautions against claims of statistical conclusiveness.

## Measures named in the specification

### Developer workflow measures

- Task completion time.
- Configuration correctness.
- Error count.
- System Usability Scale (SUS), subject to guide approval.

### RAG and safety measures

- Precision@k, recall@k, and Mean Reciprocal Rank (MRR), where gold relevance labels are available.
- Answer correctness.
- Groundedness.
- Citation correctness.
- Appropriate refusal rate.
- False refusal rate.
- Outcomes of defined indirect prompt-injection tests.

Operational scoring rubrics and metric denominators must be defined before data collection. Unlike metrics must not be combined into an unexplained single score.

## Participant privacy and approval constraints

The specification requires pseudonymous participant IDs and says not to store participant names, email addresses, or unnecessary personal information. It also prohibits collecting real company secrets or sensitive participant data.

Do not recruit participants or collect participant data until guide and applicable institutional approval has been obtained. Final sample size, recruitment, consent, study design, task order, exclusion rules, and data retention all require approval.

## Implementation status boundary

The inspected database models define `ExperimentSession` and `TaskEvent` structures, including a condition constraint limited to A, B, or C. However, database models alone do not establish that experiment endpoints, a participant workflow, timing, error-event capture, or CSV export are implemented.

The project specification lists those functions as planned experiment-mode requirements. This document describes the research design, not a claim that the experiment module is complete.

## Source basis

- `docs/SPEC.md`, version 0.1, status draft baseline for guide review, last updated 9 December 2026.
- `backend/app/models.py` for the currently defined experiment-related database models.
