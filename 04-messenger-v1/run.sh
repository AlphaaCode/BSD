#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP04 - Messenger v1 (browser only, no server) ==="
echo "  1  Sender + receiver in two tabs (talk through localStorage)"
echo "  2  Single-page secure messenger"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-2 [1]: " opt
case "${opt:-1}" in
  1) echo "[run] Opening sender.html and receiver.html - use Chrome or Edge, see README."
     open_url "$PWD/sender.html"; open_url "$PWD/receiver.html" ;;
  2) echo "[run] Opening messenger_single_page.html..."; open_url "$PWD/messenger_single_page.html" ;;
  *) fail "Unknown choice '$opt'." ;;
esac
