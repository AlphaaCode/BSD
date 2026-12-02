#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP02 - Vigenere cipher ==="
echo "  1  Vigenere web tool (browser)"
echo "  2  Vigenere encrypt/decrypt in the terminal"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-2 [1]: " opt
case "${opt:-1}" in
  1) echo "[run] Opening vigenere_web.html in your browser..."; open_url "$PWD/vigenere_web.html" ;;
  2) ensure_venv; echo "[run] python vigenere_cli.py"; "$PY" vigenere_cli.py ;;
  *) fail "Unknown choice '$opt'." ;;
esac
