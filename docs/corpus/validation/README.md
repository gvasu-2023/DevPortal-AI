# T08 Corpus Validation

Run from the repository root:

```powershell
py -3.12 -m pip install -r .\docs\corpus\validation\requirements-validation.txt
py -3.12 .\docs\corpus\validation\validate_corpus.py
```

The scripts are read-only by default.

- `validate_metadata.py` checks manifest/frontmatter consistency, required
  metadata, category-specific provenance rules, safe paths, and exact inventory.
- `hash_corpus.py` checks body-only SHA-256 values using the canonicalization in
  `docs/corpus/README.md`.
- `validate_corpus.py` runs both checks and exits non-zero if either fails.

To explicitly recalculate hashes after reviewing intended body edits:

```powershell
py -3.12 .\docs\corpus\validation\hash_corpus.py --update
```

Do not use `--update` to hide unexplained changes. Review the document diff
first, update the corpus version and changelog, then run the read-only validator.
