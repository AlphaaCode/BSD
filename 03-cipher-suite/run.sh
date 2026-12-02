#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source ../../scripts/common.sh
echo "=== TP03 - Cipher suite (Caesar + Vigenere in one page) ==="
echo "[run] Opening cipher_suite.html in your browser..."
open_url "$PWD/cipher_suite.html"
