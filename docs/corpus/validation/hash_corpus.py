#!/usr/bin/env python3
"""Check or explicitly update SHA-256 hashes for corpus Markdown bodies."""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifest.yaml"
DOC_RE = re.compile(r"(?m)^  - doc_id: ")

def read_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, flags=re.S)
    if not match:
        raise ValueError(f"{path}: missing or malformed YAML frontmatter")
    return match.group(1), match.group(2)

def digest_body(body: str) -> str:
    normalized = body.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true",
                        help="explicitly rewrite frontmatter content_hash values")
    args = parser.parse_args()

    import yaml
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    failures = []
    checked = 0
    updated = 0

    for item in manifest.get("documents", []):
        path = (ROOT / item["path"]).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
            failures.append(f"{item['doc_id']}: missing or unsafe path {item['path']}")
            continue
        front, body = read_frontmatter(path)
        actual = digest_body(body)
        match = re.search(r"(?m)^content_hash:\s*([0-9a-f]{64})\s*$", front)
        if not match:
            failures.append(f"{item['doc_id']}: missing/invalid content_hash")
            continue
        checked += 1
        if match.group(1) != actual:
            if args.update:
                front = re.sub(
                    r"(?m)^content_hash:\s*[0-9a-f]{64}\s*$",
                    f"content_hash: {actual}", front, count=1
                )
                original = path.read_text(encoding="utf-8")
                path.write_text(
                    re.sub(r"\A---\n.*?\n---\n", f"---\n{front}\n---\n",
                           original, count=1, flags=re.S),
                    encoding="utf-8", newline="\n"
                )
                updated += 1
            else:
                failures.append(f"{item['doc_id']}: hash mismatch")
    print(f"Documents checked: {checked}")
    if args.update:
        print(f"Hashes updated: {updated}")
        if failures:
            print("\n".join(failures))
            return 1
        print("HASH UPDATE: COMPLETE")
        return 0
    print(f"Hash failures: {len(failures)}")
    for failure in failures:
        print("FAIL:", failure)
    if failures:
        print("HASH VALIDATION: FAILED")
        return 1
    print("HASH VALIDATION: PASSED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
