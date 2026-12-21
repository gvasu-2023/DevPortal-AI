---
doc_id: EXT-DOCKER-001
title: "Dockerfile Reference Basics"
category: external
source_type: official-docs
source_url: "https://docs.docker.com/reference/dockerfile/"
source_version: "not-stated"
retrieved_date: 2026-12-21
license: "Docker website terms govern access to docs.docker.com; paraphrase-only summary"
content_hash: dd7f970c9b19aee8860f03975d05f1736ae33b5280a299a4fe51d45ddaeafd20
last_verified_date: 2026-12-21
tags: [external, official-documentation, docker]
trust_level: high
status: "active"
---

# Dockerfile Reference Basics

A Dockerfile is a text file containing instructions used by Docker to build an image. Instructions define build stages, select base images, copy files, configure environment variables, install dependencies, expose intended ports, and define the default process.

Common instructions include `FROM`, `RUN`, `COPY`, `ADD`, `ARG`, `ENV`, `WORKDIR`, `EXPOSE`, `CMD`, and `ENTRYPOINT`. Their exact semantics and supported options are defined by the official reference.

## Practical checks

- Start each build stage with an appropriate `FROM` instruction.
- Use `WORKDIR` to make subsequent relative paths predictable.
- Copy only the files needed by the build.
- Separate build-time arguments from runtime environment configuration.
- Understand the difference between `CMD` and `ENTRYPOINT` before defining container startup behavior.

This document is a paraphrased learning summary, not a reproduction of Docker's reference text. Consult the official reference for authoritative syntax and current behavior.

Source: [Dockerfile Reference](https://docs.docker.com/reference/dockerfile/).
