#!/usr/bin/env bash
# Deterministic gate: run before commit / after any ingestion.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/audit.py
echo
echo "== descriptions =="
grep -H "^description:" SKILL.md */SKILL.md | cut -c1-120
