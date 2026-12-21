---
doc_id: EXT-SQLA-003
title: "SQLAlchemy Unique and Check Constraints"
category: external
source_type: official-docs
source_url: "https://docs.sqlalchemy.org/en/20/core/constraints.html"
source_version: "2.0 documentation series"
retrieved_date: 2026-12-21
license: "MIT"
content_hash: 7afb4ef834ec1981b2670910870b67cbef784c0f81edf98337460d3c08636481
last_verified_date: 2026-12-21
tags: [external, official-documentation, sqlalchemy]
trust_level: high
status: "active"
---

# Unique and Check Constraints

Database constraints express rules that the database must enforce for stored data. SQLAlchemy supports single-column uniqueness through a column's `unique` option and explicit or composite uniqueness through `UniqueConstraint`.

A `CheckConstraint` represents a Boolean condition that values must satisfy. It can be attached at column or table level. The expression is passed to the database, so portability and enforcement depend on the target database's capabilities.

## Practical checks

- Use uniqueness constraints to prevent duplicate values where uniqueness is a data invariant.
- Use check constraints for simple database-enforced conditions.
- Name constraints when stable names improve diagnostics or migration management.
- Verify behavior on the actual database engine; support for some constraint types varies.

The DevPortal AI schema's actual uniqueness and check constraints are described in the internal data-model corpus.

Source: [SQLAlchemy 2.0 Constraints](https://docs.sqlalchemy.org/en/20/core/constraints.html).
