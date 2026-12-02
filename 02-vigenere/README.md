# TP02 — Vigenère cipher

**Goal:** fix Caesar's main weakness with a key made of several letters.

## Concept
A *polyalphabetic* cipher: the key word is repeated under the message and
each letter is shifted by the matching key letter:

    C[i] = (P[i] + K[i mod m]) mod 26          (m = key length)

The same plaintext letter now encrypts differently depending on its
position, which flattens letter frequencies and defeats simple frequency
analysis. It is still breakable: once the key length *m* is found
(Kasiski test, index of coincidence), the text splits into *m* Caesar
ciphers that are cracked one by one. A long, random, never-reused key turns
it into a one-time pad, which is unbreakable.

## Files
| File | What it does |
|---|---|
| `vigenere_web.html` | Encrypt/decrypt in the browser. |
| `vigenere_cli.py` | Terminal menu (in French): 1 encrypt, 2 decrypt, 3 quit. Non-letters pass through unchanged. |

## Run
Double-click `run.bat` or run `./run.sh`: option 1 opens the web tool,
option 2 starts the terminal version (standard library only).
