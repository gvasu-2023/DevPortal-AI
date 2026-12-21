---
doc_id: EXT-PY-002
title: "Python pathlib: Object-Oriented Filesystem Paths"
category: external
source_type: official-docs
source_url: "https://docs.python.org/3.12/library/pathlib.html"
source_version: "3.12.16"
retrieved_date: 2026-12-21
license: "PSF-2.0; documentation examples and code additionally 0BSD"
content_hash: 52aeffe3f4a1ec7dac8ba952f5b10c1631325577c9f0fda92826634d37e50637
last_verified_date: 2026-12-21
tags: [external, official-documentation, python]
trust_level: high
status: "active"
---

# pathlib: Object-Oriented Filesystem Paths

The `pathlib` module represents filesystem paths as objects. `Path` selects the concrete path implementation appropriate to the operating system, while pure-path classes support path manipulation without filesystem I/O.

Common operations include joining path components with `/`, checking whether a path exists, iterating through directory entries, globbing for files, resolving paths, and opening files.

## Security and correctness considerations

- Treat user-provided path components as untrusted input.
- Resolve paths and verify that a target remains within the intended base directory when containment matters.
- Distinguish lexical path manipulation from operations that access the filesystem.
- Handle missing files, permission errors, and platform-specific path behavior explicitly.

`pathlib` provides path operations; it does not automatically make arbitrary user-supplied paths safe. Application-level validation and containment checks remain necessary.

Source: [Python 3.12 pathlib documentation](https://docs.python.org/3.12/library/pathlib.html).
