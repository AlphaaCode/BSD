#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
echo "=== TP02 - CryptoBox Vigenere ==="
echo "  1  Interface web (navigateur)"
echo "  2  Version terminal"
opt="${1:-}"
[ -n "$opt" ] || read -rp "Choix 1-2 [1]: " opt
case "${opt:-1}" in
  1) f="$PWD/vigenere_web.html"
     if command -v xdg-open >/dev/null; then xdg-open "$f"; elif command -v open >/dev/null; then open "$f"; else echo "Ouvrez $f dans un navigateur"; fi ;;
  2) python3 vigenere_cli.py ;;
  *) echo "Choix inconnu '$opt'."; exit 1 ;;
esac
