#!/usr/bin/env python3
"""House-style check: no em dashes in docs, skills, templates or code.

The demo fixtures (harness/demo.py) and the rule that detects them (harness/rules.py)
contain em dashes on purpose. Generated reports are skipped.
"""
import pathlib
import sys

EM_DASH = chr(0x2014)
SKIP_FILES = {"demo.py", "rules.py"}
SKIP_DIRS = {".git", "reports", "__pycache__", ".venv", "venv", "state"}
SUFFIXES = {".md", ".py", ".yaml", ".yml", ".sh", ".json", ".txt", ".toml"}

root = pathlib.Path(__file__).resolve().parents[1]
hits = []
for p in root.rglob("*"):
    if not p.is_file() or p.suffix not in SUFFIXES or p.name in SKIP_FILES:
        continue
    if SKIP_DIRS & set(p.relative_to(root).parts):
        continue
    for n, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
        if EM_DASH in line:
            hits.append(f"{p.relative_to(root)}:{n}: {line.strip()[:100]}")

if hits:
    print("Em dashes found (house style: use a comma, colon or new sentence):")
    print("\n".join(hits))
    sys.exit(1)
print("style ok")
