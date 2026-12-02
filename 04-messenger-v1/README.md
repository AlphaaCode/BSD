# TP04 — Messenger v1 (browser only)

**Goal:** first "secure messenger": two parties exchange encrypted messages
through a shared channel.

## Concept
Symmetric encryption with a **pre-shared key**: the sender encrypts
(Caesar or Vigenère), the channel only ever holds ciphertext, and the
receiver decrypts with the same key. Whoever reads the channel without the
key sees gibberish. The weak point is the key itself, which both sides
must agree on in advance (the key-distribution problem that public-key
cryptography later solves).

## How it works
There is no server. `sender.html` appends encrypted messages to the
browser's `localStorage` (key `messages`); `receiver.html` checks it every
3 seconds and decrypts with the key you type. `messenger_single_page.html`
shows both roles on one page.

## Run
Double-click `run.bat` or run `./run.sh`, option 1 opens the sender and the
receiver as two tabs. They share `localStorage`, so use **Chrome or Edge**
(Firefox isolates `file://` pages from each other).
