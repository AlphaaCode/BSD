# TP07 — Messenger v4: multi-user chat + eavesdropper

**Goal:** a group chat, plus an attacker who listens to it.

## Concept
**Passive eavesdropping and brute force.** The relay broadcasts every
message to everyone connected, including an attacker. `hacker_bot.html`
plays that attacker: for each Caesar message it tries all 26 shifts, scores
each candidate by counting common English words, and prints the best one,
usually the real plaintext within milliseconds. A small key space gives no
security at all, which is why real systems use keys of 128 bits and more.

## How it works
- `ultimate_server.py`: WebSocket server on **ws://localhost:8764**;
  tracks usernames, announces joins/leaves, broadcasts messages.
- `ultimate_messenger.html`: chat client with Caesar, Vigenère,
  Substitution and Transposition.
- `hacker_bot.html`: connects like any other client and cracks Caesar
  traffic live.

## Run
Double-click `run.bat` or run `./run.sh`. It opens **two** chat windows
(pick a different name in each) and the hacker bot. Send a Caesar message
and watch the bot decrypt it.

See `ORIGINAL_README.md` for the original notes.
