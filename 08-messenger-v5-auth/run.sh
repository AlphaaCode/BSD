#!/usr/bin/env bash
# TP08 launcher (Linux / macOS / Git Bash). Self-contained: creates .venv, installs websockets, starts the
# server and opens two chat windows as soon as it listens (users.json starts empty). Choice 2 runs the tests.
cd "$(dirname "$0")" || exit 1
export PYTHONUTF8=1  # Python then never fails on accents or Arabic in a non-UTF-8 terminal

fail() {
  echo
  echo "[error] $*"
  echo "Something went wrong - read the messages above."
  exit 1
}

# ensure_venv REQUIREMENTS_FILE: create .venv on the first run, install the file whenever it changes, set PY.
ensure_venv() {
  local base=""
  if [ -x .venv/bin/python ]; then
    PY=.venv/bin/python
  elif [ -x .venv/Scripts/python.exe ]; then  # Git Bash on Windows
    PY=.venv/Scripts/python.exe
  else
    for candidate in python3 python; do
      if "$candidate" -c 'import sys; assert sys.version_info >= (3, 9)' 2>/dev/null; then base="$candidate"; break; fi
    done
    [ -n "$base" ] || fail "Python 3.9+ not found (Debian/Ubuntu: sudo apt install python3 python3-venv)."
    echo "[setup] Creating a Python virtual environment in .venv (first run only)..."
    "$base" -m venv .venv || fail "Could not create a venv (Debian/Ubuntu: sudo apt install python3-venv)."
    ensure_venv "$1"
    return
  fi
  if ! cmp -s "$1" ".venv/$1.installed"; then
    echo "[setup] Installing Python packages from $1..."
    "$PY" -m pip install --disable-pip-version-check -q -r "$1" || fail "pip install failed."
    cp "$1" ".venv/$1.installed"
  fi
}

run_tests() {
  ensure_venv requirements.txt
  ensure_venv requirements-dev.txt
  echo "[test] pytest (accounts + server on a free port, temporary users.json)"
  "$PY" -m pytest -q || fail "Python tests failed."
  if command -v node >/dev/null 2>&1; then
    echo "[test] node --test (page: ciphers, account rules, connection)"
    node --test tests/suite.test.js tests/ciphers.test.js tests/relay.test.js || fail "JavaScript tests failed."
  else
    echo "[skip] Node.js not found - the JavaScript tests were NOT run (install Node 18+ from https://nodejs.org)."
  fi
  echo "[ok] Tests finished."
}

echo "=== TP08 - Messenger v5 (accounts, server on port 8766) ==="
echo "  1  Start the server and open two chat windows"
echo "  2  Run the tests"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-2 [1]: " opt
case "${opt:-1}" in
  1) ensure_venv requirements.txt
     echo "[run] Starting the server on ws://localhost:8766."
     echo "      server_v5.py opens the two pages itself once the port answers (--open). Ctrl+C stops it."
     "$PY" server_v5.py --open || fail "The server stopped with an error (see above)." ;;
  2) run_tests ;;
  *) fail "Unknown choice '$opt'." ;;
esac
