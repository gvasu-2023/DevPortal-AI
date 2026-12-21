---
doc_id: EXT-SQLA-002
title: "SQLAlchemy Session Basics and Transactions"
category: external
source_type: official-docs
source_url: "https://docs.sqlalchemy.org/en/20/orm/session_basics.html"
source_version: "2.0 documentation series"
retrieved_date: 2026-12-21
license: "MIT"
content_hash: 3274e8edda2b54f95c667fe5952ff88b7fb7be0e13b52f333257fcd27a9ee943
last_verified_date: 2026-12-21
tags: [external, official-documentation, sqlalchemy]
trust_level: high
status: "active"
---

# Session Basics and Transactions

A SQLAlchemy `Session` is the primary ORM interface for database operations. It maintains the objects associated with a unit of work and coordinates database queries and changes through an engine connection and transaction.

A common pattern is to create a session, perform operations, commit when writes should be persisted, and close the session. Context managers provide a structured way to close sessions. Transaction context managers can commit on success and roll back when an exception escapes the block.

## Practical checks

- Scope sessions to a request or unit of work rather than sharing one global session across unrelated operations.
- Commit only when the operation intends to persist changes.
- Roll back after a failed transaction before reusing the session.
- Close sessions reliably.
- Keep transaction boundaries explicit in code that performs multiple writes.

The exact session lifecycle in DevPortal AI is defined by its internal database module documentation.

Source: [SQLAlchemy 2.0 Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html).
