---
doc_id: INT-TRBL-004
title: Rejected Unsafe Paths and Symlinked Projects
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: e8173e70c3faead0ef6e49805d9af5818e3d6314e5d7c757c37422a9f6d62603
last_verified_date: 2026-12-21
tags: [troubleshooting, generator, scorecard, filesystem, path-safety, symlink]
trust_level: high
status: "active"
---

# Rejected Unsafe Paths and Symlinked Projects

## Symptom

A generation or scorecard request is rejected with HTTP `422`, or generation fails because a target already exists. These outcomes can be intentional safety controls rather than application defects.

## Generator path controls

The golden-path generator accepts a project slug, not a caller-supplied output path. The slug is validated against the generator's naming rules, including:

- 3–50 characters.
- Lowercase letters, digits, and hyphens.
- Starts with a letter and ends with a letter or digit.
- Windows reserved names are rejected.

The generator uses a configured output base directory. It checks the output base and target for symlinks, resolves the target and verifies containment under the output base, and creates the project directory exclusively so an existing project is not overwritten.

If generation fails after directory creation, cleanup is scoped to the directory created for that generation attempt.

## Scorecard path controls

The scorecard API also accepts a validated project slug rather than an arbitrary filesystem path. It resolves the project under the configured generated-project directory and rejects unsafe path conditions. A caller cannot use this API to ask the scorecard engine to inspect an unrelated path on the machine.

The secret-hygiene scan skips symlinks rather than following them.

## Resolution

1. Use a valid project slug that follows the documented naming rules.
2. Do not submit absolute paths, parent-directory traversal, or path separators as a project identifier.
3. If the target project already exists, choose a new slug or inspect the existing project; generation does not overwrite it.
4. If the configured output directory or target is a symlink, inspect the filesystem configuration and use a normal directory within the approved output base.
5. Do not manually bypass the checks by changing the requested path.

## Error interpretation

- Invalid slug or rejected path: request validation/path-safety failure, generally HTTP `422`.
- Existing target: conflict, HTTP `409`.
- Unknown template: HTTP `404`.
- Missing generated project during scorecard evaluation: HTTP `404`.

## Security boundary

These controls reduce path traversal, symlink, and overwrite risks in the local prototype. They are not a claim of complete protection against every filesystem race or hostile multi-user environment. The implementation review recorded a theoretical time-of-check/time-of-use limitation; the prototype is scoped as a local, single-user research system.
