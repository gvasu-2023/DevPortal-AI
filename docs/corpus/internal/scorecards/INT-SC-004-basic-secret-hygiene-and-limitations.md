---
doc_id: INT-SC-004
title: "Basic Secret Hygiene Check and Scorecard Limitations"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 3bf40ef5ed1f24270ad0ca9017decdfb37def0fcb08b9d4bbe5dc8635aa032b1
last_verified_date: 2026-12-21
tags: [scorecard, secret-hygiene, security, limitations]
trust_level: high
status: "active"
---

# Basic Secret Hygiene Check and Scorecard Limitations

## Purpose and disclaimer

The `basic_secret_hygiene` check performs a non-destructive text scan for a small set of high-confidence secret patterns. Its explicit disclaimer is:

> Automated baseline checks only; not a comprehensive security audit.

It is a baseline hygiene signal, not a substitute for a dedicated secret scanner, code review, threat model, or security assessment.

## Files considered

The scanner walks the project tree without following directory symlinks. It skips symlinked files and directories and always excludes directories named:

- `.venv`
- `venv`
- `__pycache__`
- `.git`
- `.pytest_cache`

It also applies a limited `.gitignore`-style rule matcher. This matcher supports a subset of common patterns; it is not a complete implementation of Git's ignore semantics.

Files larger than 1 MiB are not scanned and make the scan incomplete. Files that cannot be statted or read also make the scan incomplete. Files containing a NUL byte are treated as binary and skipped. Files that cannot be decoded as UTF-8 are skipped.

## Patterns detected

The implementation searches for:

- PEM-style private-key header lines.
- AWS access-key identifiers matching the `AKIA` pattern followed by 16 uppercase alphanumeric characters.
- GitHub token-like strings beginning with configured `ghp_`, `gho_`, `ghu_`, `ghs_`, or `ghr_` prefixes and a sufficiently long token body.
- Quoted assignments to `api_key`, `secret`, `password`, or `access_token`, unless the value is treated as a placeholder.

Values considered placeholders include empty values, values containing `example`, `changeme`, or `your_` (case-insensitive), and values enclosed in angle brackets.

## Result behavior

- If one or more configured patterns match, the check fails and reports the finding type plus relative file path and line number. Matched secret values are not included in the result.
- If no pattern matches but one or more files could not be inspected because of size or I/O errors, the check fails with an incomplete-scan reason.
- If no high-confidence patterns are found and no incomplete files were recorded, the check passes.

Binary and non-UTF-8 files are intentionally excluded rather than treated as failed scans.

## Known limitations

1. **Not comprehensive:** patterns cover only a small set of token formats and assignment names. Other secrets can be missed.
2. **False positives and false negatives:** heuristic pattern matching cannot determine whether a value is active, valid, or sensitive in context.
3. **Incomplete file coverage:** binary and non-UTF-8 files are skipped; files above 1 MiB and unreadable files cause an incomplete result.
4. **Ignore semantics:** the `.gitignore` matcher implements only a subset of Git behavior.
5. **No external validation:** the scanner does not call secret-management providers, validate tokens, or inspect repository history.
6. **No security certification:** an overall all-pass scorecard is not evidence that a project is secure.

## Safe interpretation

Treat a failed finding as a prompt for controlled inspection and remediation. Do not copy secret values into logs, tickets, chat, or evaluation datasets. Treat an all-pass result as “no configured high-confidence pattern was found in the scanned text files,” not “no secrets exist.”
