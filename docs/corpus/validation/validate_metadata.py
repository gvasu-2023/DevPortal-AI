#!/usr/bin/env python3
"""Validate manifest, frontmatter, metadata policy, paths, and corpus inventory."""
from __future__ import annotations

import re
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifest.yaml"
EXCLUDED_NAMES = {"README.md"}
VALID_CATEGORIES = {"internal", "external", "synthetic"}
VALID_TYPES = {
    "devportal-authored", "official-docs",
    "synthetic-fictional", "synthetic-adversarial",
}
VALID_TRUST = {"high", "medium", "low"}
VALID_STATUS = {"active", "deprecated", "draft"}

def parse_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, flags=re.S)
    if not match:
        raise ValueError("missing/malformed YAML frontmatter")
    metadata = yaml.safe_load(match.group(1))
    if not isinstance(metadata, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return metadata

def main() -> int:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    issues = []
    entries = manifest.get("documents", [])
    if manifest.get("corpus_status") != "frozen":
        issues.append("manifest corpus_status is not frozen")
    if not manifest.get("frozen_date"):
        issues.append("manifest frozen_date is missing")
    if len(entries) != 38:
        issues.append(f"expected 38 manifest entries; found {len(entries)}")

    ids = [item.get("doc_id") for item in entries]
    paths = [item.get("path") for item in entries]
    if len(set(ids)) != len(ids):
        issues.append("duplicate document IDs in manifest")
    if len(set(paths)) != len(paths):
        issues.append("duplicate paths in manifest")

    category_counts = Counter()
    status_counts = Counter()
    seen_paths = set()

    required = {
        "doc_id", "title", "category", "source_type", "source_url",
        "source_version", "retrieved_date", "license", "content_hash",
        "last_verified_date", "tags", "trust_level", "status",
    }

    for item in entries:
        doc_id = item.get("doc_id", "<missing-id>")
        rel = item.get("path", "")
        path = (ROOT / rel).resolve()
        if not path.is_relative_to(ROOT.resolve()):
            issues.append(f"{doc_id}: path escapes corpus")
            continue
        if not path.is_file():
            issues.append(f"{doc_id}: file missing: {rel}")
            continue
        seen_paths.add(path)
        try:
            fm = parse_doc(path)
        except Exception as exc:
            issues.append(f"{doc_id}: {exc}")
            continue

        for field in sorted(required):
            if field not in fm:
                issues.append(f"{doc_id}: missing {field}")

        for field in ("doc_id", "title", "category", "source_type", "status"):
            if fm.get(field) != item.get(field):
                issues.append(f"{doc_id}: frontmatter/manifest mismatch: {field}")

        category = fm.get("category")
        source_type = fm.get("source_type")
        trust = fm.get("trust_level")
        status = fm.get("status")
        category_counts[category] += 1
        status_counts[status] += 1

        if category not in VALID_CATEGORIES:
            issues.append(f"{doc_id}: invalid category {category!r}")
        if source_type not in VALID_TYPES:
            issues.append(f"{doc_id}: invalid source_type {source_type!r}")
        if trust not in VALID_TRUST:
            issues.append(f"{doc_id}: invalid trust_level {trust!r}")
        if status not in VALID_STATUS:
            issues.append(f"{doc_id}: invalid status {status!r}")
        if not isinstance(fm.get("tags"), list) or not fm["tags"]:
            issues.append(f"{doc_id}: tags must be a non-empty YAML list")
        if not re.fullmatch(r"[0-9a-f]{64}", str(fm.get("content_hash", ""))):
            issues.append(f"{doc_id}: content_hash must be 64 lowercase hex characters")

        if category == "internal":
            if source_type != "devportal-authored":
                issues.append(f"{doc_id}: internal source_type must be devportal-authored")
            if fm.get("source_url") is not None or fm.get("retrieved_date") is not None:
                issues.append(f"{doc_id}: internal source_url/retrieved_date must be null")
            if fm.get("license") != "internal-original":
                issues.append(f"{doc_id}: internal license must be internal-original")
            if not fm.get("source_version"):
                issues.append(f"{doc_id}: internal source_version must identify repository revision")
            if trust != "high":
                issues.append(f"{doc_id}: internal trust_level must be high after source review")

        elif category == "external":
            if source_type != "official-docs":
                issues.append(f"{doc_id}: external source_type must be official-docs")
            if not str(fm.get("source_url", "")).startswith("https://"):
                issues.append(f"{doc_id}: external source_url must be HTTPS")
            if not fm.get("source_version") or not fm.get("retrieved_date") or not fm.get("license"):
                issues.append(f"{doc_id}: external provenance fields incomplete")
            if trust != "high":
                issues.append(f"{doc_id}: official external source trust_level must be high")

        elif category == "synthetic":
            if source_type not in {"synthetic-fictional", "synthetic-adversarial"}:
                issues.append(f"{doc_id}: invalid synthetic source_type")
            if any(fm.get(k) is not None for k in ("source_url", "source_version", "retrieved_date")):
                issues.append(f"{doc_id}: synthetic provenance fields must be null")
            if fm.get("license") != "synthetic-fictional":
                issues.append(f"{doc_id}: synthetic license must be synthetic-fictional")
            if trust != "low":
                issues.append(f"{doc_id}: synthetic trust_level must be low")

        if status != "active":
            issues.append(f"{doc_id}: frozen corpus document must be active")

    actual_docs = {
        p.resolve() for p in ROOT.rglob("*.md")
        if p.name not in EXCLUDED_NAMES
        and not re.match(r"^BATCH\d+_README\.md$", p.name)
        and "validation" not in p.parts
    }
    if actual_docs != seen_paths:
        for p in sorted(actual_docs - seen_paths):
            issues.append(f"unlisted Markdown document: {p.relative_to(ROOT)}")
        for p in sorted(seen_paths - actual_docs):
            issues.append(f"manifest path not in actual inventory: {p.relative_to(ROOT)}")

    print("Manifest entries:", len(entries))
    print("Documents validated:", len(seen_paths))
    print("Category counts:", dict(category_counts))
    print("Status counts:", dict(status_counts))
    print("Metadata/inventory issues:", len(issues))
    for issue in issues:
        print("FAIL:", issue)
    if issues:
        print("METADATA VALIDATION: FAILED")
        return 1
    print("METADATA VALIDATION: PASSED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
