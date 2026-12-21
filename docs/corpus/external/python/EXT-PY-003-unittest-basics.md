---
doc_id: EXT-PY-003
title: "Python unittest: Testing Framework Basics"
category: external
source_type: official-docs
source_url: "https://docs.python.org/3.12/library/unittest.html"
source_version: "3.12.16"
retrieved_date: 2026-12-21
license: "PSF-2.0; documentation examples and code additionally 0BSD"
content_hash: 0448351c33aa9b620dd883a25fbb4d0466fe38b53f3af844add5e410ce41fec8
last_verified_date: 2026-12-21
tags: [external, official-documentation, python]
trust_level: high
status: "active"
---

# unittest: Testing Framework Basics

Python's `unittest` module provides test cases, assertions, setup and teardown hooks, and a command-line test runner. A test case is commonly defined by subclassing `unittest.TestCase`; test methods use names beginning with `test`.

Assertions such as equality checks, truth checks, and expected-exception checks express the behavior a test is intended to verify. Setup and teardown methods support preparing and cleaning up per-test state.

## Running tests

```powershell
python -m unittest
python -m unittest -v
```

The module can run test modules, classes, or individual test methods. It also supports test discovery when invoked without explicit test targets.

## Relevance to this project

DevPortal AI currently uses pytest for its backend suite. The standard-library `unittest` documentation is useful background for test-case structure and assertions, but it does not imply that the project uses unittest as its test runner.

Source: [Python 3.12 unittest documentation](https://docs.python.org/3.12/library/unittest.html).
