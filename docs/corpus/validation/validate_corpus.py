#!/usr/bin/env python3
"""Run all read-only T08 corpus validation checks."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
scripts = ["validate_metadata.py", "hash_corpus.py"]
for script in scripts:
    print(f"\n=== {script} ===", flush=True)
    result = subprocess.run([sys.executable, str(HERE / script)], check=False)
    if result.returncode:
        raise SystemExit(result.returncode)
print("\nT08 CORPUS VALIDATION: PASSED")
