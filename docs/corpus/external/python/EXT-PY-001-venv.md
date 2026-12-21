---
doc_id: EXT-PY-001
title: "Python venv: Creation of Virtual Environments"
category: external
source_type: official-docs
source_url: "https://docs.python.org/3.12/library/venv.html"
source_version: "3.12.16"
retrieved_date: 2026-12-21
license: "PSF-2.0; documentation examples and code additionally 0BSD"
content_hash: 069d25df77dfc6674e8372057eff09cead9180bffe4df0c5a0312a127ba8ad5d
last_verified_date: 2026-12-21
tags: [external, official-documentation, python]
trust_level: high
status: "active"
---

# venv: Creation of Virtual Environments

The `venv` module creates lightweight Python environments with their own interpreter context and installed packages. By default, packages in the base Python installation are isolated from packages installed into the environment.

A virtual environment is normally created inside or alongside a project, often as `.venv`. It should not be committed to source control, is generally disposable, and should be recreated rather than moved between locations.

## Windows workflow

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The activation command changes the shell's PATH so that the environment's interpreter and scripts are selected. Activation is convenient but not strictly required; the environment's Python executable can be invoked directly.

## Reproducibility notes

- Record dependencies in a requirements or lock file.
- Recreate the environment from the declared Python version and dependencies.
- Do not rely on a copied `.venv` being portable.
- Keep environment directories out of Git.

Source: [Python 3.12 venv documentation](https://docs.python.org/3.12/library/venv.html).
