#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP01 - Caesar cipher ==="
echo "  1  Caesar GUI (desktop app)"
echo "  2  Caesar web tool (browser)"
echo "  3  Caesar encryption in the terminal"
echo "  4  Alphabet -> number matrix (A=0 ... Z=25)"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choose 1-4 [1]: " opt
case "${opt:-1}" in
  1) script=caesar_gui.py ;;
  2) echo "[run] Opening caesar_web.html in your browser..."; open_url "$PWD/caesar_web.html"; exit 0 ;;
  3) script=caesar_cli.py ;;
  4) script=alphabet_matrix.py ;;
  *) fail "Unknown choice '$opt'." ;;
esac
ensure_venv
echo "[run] python $script"
"$PY" "$script" || fail "$script exited with an error (the GUI needs Tk: sudo apt install python3-tk)."
