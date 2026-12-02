#!/usr/bin/env bash
# TP04 launcher (Linux / macOS / Git Bash). Self-contained: nothing to install to use the pages.
cd "$(dirname "$0")" || exit 1

fail() {
  echo
  echo "[error] $*"
  echo "Something went wrong - read the messages above."
  exit 1
}

# open_url FILE: open in the default browser (Linux, macOS, Git Bash).
open_url() {
  if command -v xdg-open >/dev/null 2>&1; then xdg-open "$1" >/dev/null 2>&1 &
  elif command -v open >/dev/null 2>&1; then open "$1"
  elif command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c start "" "$1"
  else echo "Open this in your browser: $1"
  fi
}

echo "=== TP04 - Messenger v1 (browser only, no server) ==="
echo "  1  Open the sender and the receiver (two tabs)"
echo "  2  Run the tests"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-2 [1]: " opt
case "${opt:-1}" in
  1) # Both tabs must be in the SAME browser: they share its localStorage (Chrome or Edge, see README).
     echo "[run] Opening sender.html and receiver.html in your browser..."
     open_url "$PWD/sender.html"; open_url "$PWD/receiver.html" ;;
  2) # The ciphers are JavaScript (they run in the browser), so the tests need Node.js only.
     command -v node >/dev/null 2>&1 || fail "Node.js not found: install Node 18+ from https://nodejs.org to run the tests."
     echo "[test] node --test (JavaScript)"
     node --test tests/suite.test.js tests/channel.test.js || fail "JavaScript tests failed."
     echo "[ok] Tests finished." ;;
  *) fail "Unknown choice '$opt'." ;;
esac
