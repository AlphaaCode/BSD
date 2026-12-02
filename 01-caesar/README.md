# TP01 — Caesar cipher

**Goal:** implement the oldest substitution cipher and see why it is weak.

## Concept
Each letter is mapped to a number (A=0 … Z=25) and shifted by a key *k*:

    encrypt: C = (P + k) mod 26        decrypt: P = (C − k) mod 26

It is a *symmetric* cipher (same key both ways) with only **25 useful keys**,
so an attacker can simply try them all (brute force, see TP07's hacker bot).
It also keeps letter frequencies intact (`E` is still the most common
letter, just renamed), so frequency analysis breaks it too.

## Files
| File | What it does |
|---|---|
| `alphabet_matrix.py` | Builds and prints the letter → number table the cipher relies on. |
| `caesar_cli.py` | Encrypts messages in the terminal (message + integer key, `exit` to quit). |
| `caesar_gui.py` | Desktop app (CustomTkinter) to encrypt/decrypt. |
| `caesar_web.html` | Same tool in the browser, no install. |

## Run
Double-click `run.bat` (Windows) or run `./run.sh` (Linux/macOS) and pick
1–4. The first run creates `.venv` and installs `customtkinter`.
