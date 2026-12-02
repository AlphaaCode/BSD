#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check pytest
echo "=== Tests Python ==="; .venv/bin/python -m pytest -q tests
echo "=== Tests JavaScript ==="
if command -v node >/dev/null; then node --test tests/vigenere.test.js; else echo "Node.js absent : tests JavaScript ignores."; fi
