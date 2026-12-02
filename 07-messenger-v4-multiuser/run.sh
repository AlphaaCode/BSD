#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP07 - Messenger v4 - multi-user chat + eavesdropper ==="
ensure_venv
run_server "ultimate_server.py on ws://localhost:8764" "$PY" ultimate_server.py
wait_port 8764 30 || fail "Nothing is listening on port 8764 - read the server output above."
echo "[run] Opening two chat users and the hacker bot..."
open_url "$PWD/ultimate_messenger.html"
open_url "$PWD/ultimate_messenger.html"
open_url "$PWD/hacker_bot.html"
echo "Server running - press Ctrl+C to stop it."
wait
