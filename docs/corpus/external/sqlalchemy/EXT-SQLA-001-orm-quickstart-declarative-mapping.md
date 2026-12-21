---
doc_id: EXT-SQLA-001
title: "SQLAlchemy ORM Quick Start and Declarative Mapping"
category: external
source_type: official-docs
source_url: "https://docs.sqlalchemy.org/en/20/orm/quickstart.html"
source_version: "2.0 documentation series"
retrieved_date: 2026-12-21
license: "MIT"
content_hash: ea6ff3d9e13b2d6858aeb8556401708b142c353c108526ca5e9d94b9ef9da631
last_verified_date: 2026-12-21
tags: [external, official-documentation, sqlalchemy]
trust_level: high
status: "active"
---

# ORM Quick Start and Declarative Mapping

SQLAlchemy's ORM maps Python classes to relational tables. Declarative mapping combines class definitions, mapped attributes, and table metadata. Primary-key columns identify rows; mapped columns can specify SQL types, nullability, defaults, and constraints. Relationships describe associations between mapped classes.

An `Engine` manages database connectivity and connection pooling. Metadata can create the declared tables in a target database. ORM objects are added to a `Session`, which coordinates persistence and queries.

## Practical concepts

- Define mapped classes and columns to represent the data model.
- Declare primary keys and constraints as part of the schema.
- Create an engine for the database URL.
- Use a session to add, query, modify, and delete mapped objects.
- Use context-managed sessions to make resource lifetimes explicit.

The SQLAlchemy 2.0 documentation uses modern typed declarative patterns such as `Mapped` and `mapped_column`. DevPortal AI's actual model implementation is documented separately in its internal corpus.

Source: [SQLAlchemy 2.0 ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html).
