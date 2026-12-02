#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP06 - Messenger v3 - 4 ciphers ==="
ensure_venv
run_server "server_4ciphers.py on ws://localhost:8763" "$PY" server_4ciphers.py
wait_port 8763 30 || fail "Nothing is listening on port 8763 - read the server output above."
echo "[run] Opening the sender and the receiver..."
open_url "$PWD/sender_4ciphers.html"
open_url "$PWD/receiver_4ciphers.html"
echo "Server running - press Ctrl+C to stop it."
wait
