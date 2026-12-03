#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP08 - Messenger v5 - accounts with salted password hashes ==="
ensure_venv
run_server "server_v5.py on ws://localhost:8766" "$PY" server_v5.py
wait_port 8766 30 || fail "Nothing is listening on port 8766 - read the server output above."
echo "[run] Opening two clients (register two users)..."
open_url "$PWD/client_v5.html"
open_url "$PWD/client_v5.html"
echo "Server running - press Ctrl+C to stop it."
wait
