# TP05 — Messenger v2: WebSocket relay

**Goal:** move the messenger onto a real network with a server in the
middle.

## Concept
**End-to-end encryption with an untrusted relay.** Messages are encrypted
in the sender's browser and decrypted in the receiver's browser; the
server only forwards ciphertext and never sees the key. Even if the server
is compromised, the attacker learns only who talks and when (metadata),
not what is said.

## How it works
- `server.py`: Python `websockets` server on **ws://localhost:8762**; it
  relays every JSON message to all other connected clients.
- `sender_websocket.html`: pick Caesar or Vigenère, enter a key, send.
- `receiver_websocket.html`: receives ciphertext and decrypts it with the
  key you enter. A wrong key gives a wrong plaintext.

## Run
Double-click `run.bat` or run `./run.sh`. It installs `websockets` into
`.venv` on the first run, starts the server in its own window, waits until
port 8762 answers, then opens the sender and the receiver. Close the
server window (or press Ctrl+C in `run.sh`) to stop.

See `ORIGINAL_README.md` for the original notes.
