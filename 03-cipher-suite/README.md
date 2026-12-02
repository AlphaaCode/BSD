# TP03 — Cipher suite

**Goal:** combine TP01 and TP02 into one tool to compare the two ciphers on
the same text.

## Concept
Same message, two ciphers: Caesar (one shift for the whole text, 25 keys)
and Vigenère (one shift per key letter). Encrypting a long text with both
shows the difference: Caesar ciphertext keeps the shape of the language,
while Vigenère spreads it out.

## How it works
A single self-contained HTML page (`cipher_suite.html`): choose the
cipher, type the text and key, encrypt or decrypt. Everything runs in the
browser, nothing is sent anywhere.

## Run
Double-click `run.bat` or run `./run.sh`; the page opens in your browser.
