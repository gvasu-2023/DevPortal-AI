---
doc_id: EXT-GHA-001
title: "GitHub Actions Workflow Syntax Basics"
category: external
source_type: official-docs
source_url: "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "CC-BY-4.0 for documentation/content; repository code is MIT"
content_hash: 796568fe97150777f0672bd087e735ad602298be939495aeef4d6f407a878c98
last_verified_date: 2026-12-21
tags: [external, official-documentation, github-actions]
trust_level: high
status: "active"
---

# Workflow Syntax Basics

A GitHub Actions workflow is a YAML file that defines an automated process. A workflow can be triggered by repository events, schedules, or other supported events. It contains one or more jobs; jobs run in parallel by default unless dependencies are declared.

Each job selects a runner environment and contains ordered steps. A step can execute shell commands or invoke an action. Workflow configuration also supports conditions, environment variables, permissions, and reusable contexts.

## Practical checks

- Store workflow YAML files under `.github/workflows/`.
- Define the events that should trigger the workflow.
- Select an explicit runner with `runs-on`.
- Keep steps ordered and give important steps descriptive names.
- Grant only the permissions the workflow requires.
- Pin actions to an appropriate version or immutable commit reference; GitHub recommends commit SHAs for the strongest stability.

Source: [GitHub Actions Workflow Syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
