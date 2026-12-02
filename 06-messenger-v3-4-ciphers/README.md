# TP06 — Messenger v3: four ciphers

**Goal:** add the two other classical cipher families to the messenger.

## Concept
Classical ciphers do one of two things to the text:
- **Substitution** replaces letters: Caesar, Vigenère, and a general
  *monoalphabetic substitution* whose key is a full 26-letter alphabet
  (26! ≈ 4·10²⁶ keys, too many to brute-force, but frequency analysis still
  breaks it).
- **Transposition** keeps the letters and changes their order: here a
  *columnar transposition* that writes the text in rows and reads it by
  column. Letter frequencies stay identical, which is how it is detected.

Modern block ciphers such as AES chain both operations over many rounds
(Shannon's *confusion and diffusion*).

## How it works
Same relay design as TP05 (the server forwards ciphertext only), on
**ws://localhost:8763**. Sender and receiver pages offer Caesar, Vigenère,
Substitution and Transposition.

## Run
Double-click `run.bat` or run `./run.sh`: server window + sender + receiver.
