#!/usr/bin/env bash
# TP01 launcher (Linux / macOS / Git Bash). Self-contained: creates .venv, installs the packages, runs what you pick.
cd "$(dirname "$0")" || exit 1
export PYTHONUTF8=1  # Python then never fails on accents or arrows in a non-UTF-8 terminal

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

# open_url URL_OR_FILE: open in the default browser (Linux, macOS, Git Bash).
open_url() {
  if command -v xdg-open >/dev/null 2>&1; then xdg-open "$1" >/dev/null 2>&1 &
  elif command -v open >/dev/null 2>&1; then open "$1"
  elif command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c start "" "$1"
  else echo "Open this in your browser: $1"
  fi
}

run_tests() {
  ensure_venv requirements.txt
  ensure_venv requirements-dev.txt
  echo "[test] pytest (Python)"
  "$PY" -m pytest -q || fail "Python tests failed."
  if command -v node >/dev/null 2>&1; then
    echo "[test] node --test (JavaScript)"
    node --test tests/caesar.test.js || fail "JavaScript tests failed."
  else
    echo "[skip] Node.js not found - the JavaScript tests were NOT run (install Node 18+ from https://nodejs.org)."
  fi
  echo "[ok] Tests finished."
}

echo "=== TP01 - Caesar cipher ==="
echo "  1  Caesar GUI (desktop app)"
echo "  2  Caesar web tool (browser)"
echo "  3  Caesar cipher in the terminal"
echo "  4  Alphabet -> number matrix (A=0 ... Z=25)"
echo "  5  Run the tests"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-5 [1]: " opt
case "${opt:-1}" in
  1) script=caesar_gui.py ;;
  2) echo "[run] Opening caesar_web.html in your browser..."; open_url "$PWD/caesar_web.html"; exit 0 ;;
  3) script=caesar_cli.py ;;
  4) script=alphabet_matrix.py ;;
  5) run_tests; exit 0 ;;
  *) fail "Unknown choice '$opt'." ;;
esac
ensure_venv requirements.txt
echo "[run] python $script"
"$PY" "$script" || fail "$script exited with an error (the GUI needs Tk: sudo apt install python3-tk)."
