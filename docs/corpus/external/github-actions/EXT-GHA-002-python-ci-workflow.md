---
doc_id: EXT-GHA-002
title: "GitHub Actions: Build and Test Python"
category: external
source_type: official-docs
source_url: "https://docs.github.com/en/actions/tutorials/build-and-test-code/python"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "CC-BY-4.0 for documentation/content; repository code is MIT"
content_hash: 35fe1e87e871a8e0db2590f98a0e141074a81bda1cd75cdd144e457e8809e716
last_verified_date: 2026-12-21
tags: [external, official-documentation, github-actions]
trust_level: high
status: "active"
---

# Build and Test Python with GitHub Actions

GitHub's Python workflow tutorial describes a CI process that checks out source code, configures a Python runtime, installs dependencies, and runs build or test commands on a hosted runner.

The `actions/setup-python` action makes the selected Python version explicit. Dependencies can be installed from a requirements file, and dependency caching can reduce repeated installation work. Tests can be run using the same commands used locally, including pytest.

## Practical checks

- Select a Python version that the project supports.
- Install dependencies from the project's declared dependency file.
- Run the project's real test command.
- Use a matrix only when multiple operating systems or Python versions are part of the intended compatibility target.
- Do not assume the runner's default Python version is stable; configure it explicitly.

The examples on the official page evolve. Check the live documentation before copying action versions or workflow syntax into a project.

Source: [GitHub Actions Building and Testing Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python).
