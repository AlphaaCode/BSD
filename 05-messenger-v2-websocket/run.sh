#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP05 - Messenger v2 - WebSocket relay + Caesar/Vigenere ==="
ensure_venv
run_server "server.py on ws://localhost:8762" "$PY" server.py
wait_port 8762 30 || fail "Nothing is listening on port 8762 - read the server output above."
echo "[run] Opening the sender and the receiver..."
open_url "$PWD/sender_websocket.html"
open_url "$PWD/receiver_websocket.html"
echo "Server running - press Ctrl+C to stop it."
wait
