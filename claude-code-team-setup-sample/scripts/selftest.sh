#!/usr/bin/env bash
# One command to prove the sample works on this machine.
set -euo pipefail
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" -m pytest -q
python3 scripts/hooks_selftest.py | tail -3
