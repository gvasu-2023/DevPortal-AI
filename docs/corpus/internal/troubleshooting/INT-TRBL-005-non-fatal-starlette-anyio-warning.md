---
doc_id: INT-TRBL-005
title: Known Non-Fatal Starlette and AnyIO Deprecation Warning
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 3009fbfaef0b916a06d5b1d26738a11d227318e17ce4fb8893bb5b7ae1d65286
last_verified_date: 2026-12-21
tags: [troubleshooting, testing, pytest, starlette, anyio, deprecation]
trust_level: high
status: "active"
---

# Known Non-Fatal Starlette and AnyIO Deprecation Warning

## Observed warning

Project test runs have reported a deprecation warning referring to Starlette's use of the `anyio.abc.BlockingPortal` alias and indicating that `anyio.from_thread.BlockingPortal` should be used instead.

The warning appeared alongside successful test summaries, including the recorded T07 full-suite result of 83 passed tests and one warning.

## What it means

A deprecation warning indicates that a dependency is using an API marked for future removal or replacement. It is not, by itself, evidence that a test failed or that an endpoint is unavailable.

The warning is associated with the Starlette/AnyIO dependency interaction in the test environment. Do not attribute it to a specific application module without additional evidence.

## How to assess a test run

1. Read the complete pytest summary.
2. Confirm the number of failed and errored tests is zero.
3. Record the warning text and installed Starlette/AnyIO versions when investigating dependency compatibility.
4. Treat the warning as non-fatal only when the test process exits successfully and the test summary confirms no failures.

## Maintenance approach

Do not suppress the warning merely to make test output look clean. Check dependency release notes and compatibility constraints before changing pinned dependencies. Any dependency upgrade should be a separately reviewed change with the full test suite rerun.

## Evidence and boundaries

The project has observed this warning in actual test output. This document does not claim that every future environment will emit it, that the warning is harmless under all circumstances, or that a dependency upgrade has already resolved it.
