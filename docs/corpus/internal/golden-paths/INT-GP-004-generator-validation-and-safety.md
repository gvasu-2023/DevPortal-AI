---
doc_id: INT-GP-004
title: "Golden-Path Generator Validation and Safety Rules"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: a86ffc31832c4b4b4fb570ac6756e4c2f06702fa721281f839fc625fd2764d5c
last_verified_date: 2026-12-21
tags: [golden-path, validation, path-safety, filesystem]
trust_level: high
status: "active"
---

# Golden-Path Generator Validation and Safety Rules

## Input validation

The generator validates inputs before writing the project.

### Service slug

`service_name` must:

- Be a string and is trimmed.
- Contain 3–50 characters.
- Start with a lowercase letter.
- End with a lowercase letter or digit.
- Contain only lowercase letters, digits, and hyphens.
- Not equal a reserved Windows device name: `con`, `prn`, `aux`, `nul`, `com1`–`com9`, or `lpt1`–`lpt9`.

The pattern is `^[a-z][a-z0-9-]{1,48}[a-z0-9]$`. Invalid input raises `InvalidGenerationInputError`.

### Owner and description

`owner` must be a string, is trimmed, has line breaks normalized to spaces, cannot be blank, and is limited to 120 characters.

`description` must be a string, is trimmed, has line breaks normalized to spaces, and is limited to 300 characters. A blank description is replaced with a default description naming the `fastapi-service` golden-path template.

### Python version and template ID

Only registered template IDs are accepted. The current Python-version allowlist is `3.11` and `3.12`; the default is `3.12`. Unsupported values are rejected.

## Output path controls

The generator resolves the output base and candidate target directory and verifies that the target remains directly inside the configured output base under the validated service slug.

It rejects:
- A configured output base that is a symbolic link.
- A target project path that is a symbolic link.
- A resolved target that escapes the configured output directory.
- A resolved target whose relative path is not exactly the validated service slug.

The target directory is created with exclusive directory creation (`exist_ok=False`). If it already exists, the generator raises `ProjectAlreadyExistsError`; it does not overwrite an existing project.

## File writing and cleanup

The generator renders the registered template files, creates parent directories as needed, and writes UTF-8 text with LF newlines. It then performs post-generation validation.

If an exception occurs after the new target directory has been created, the generator attempts scoped cleanup of that newly created target directory, provided it still exists and is not a symlink. This cleanup is not a general-purpose deletion facility.

## Post-generation validation

`validate_generated_project` does not execute generated code. It checks:

1. All eight required files exist and contain non-whitespace text.
2. Python files found under the project parse with `ast.parse`.
3. The README includes the expected project heading when a service name is supplied, plus `Setup`, `Testing`, `API Endpoints`, and `Docker` headings.
4. The Dockerfile contains the expected `FROM`, `WORKDIR`, `COPY`, and `CMD` directives.
5. The CI workflow contains the configured markers `name:`, `on:`, `jobs:`, and `pytest`.
6. `requirements.txt` contains the four expected pinned dependency lines.

A passing report establishes these structural checks only. It does not establish that Docker builds, GitHub Actions executes successfully, dependencies install in every environment, or the generated service is production-ready.

## Operational caveats

The implementation checks for symlinks and validates resolved paths, and exclusive directory creation prevents ordinary overwrite races. Filesystem state can still change between checks and writes; the implementation should be treated as a local prototype safety boundary, not as a hardened multi-tenant filesystem sandbox.
