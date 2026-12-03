# TP08 — Messenger v5: accounts and password hashing

**Goal:** know *who* is talking: user accounts, login, sessions,
private chats.

## Concept
**Never store passwords; store salted hashes.** On registration the server
draws a random 16-byte salt and stores `SHA-256(password + salt)` together
with the salt in `users.json`. On login it recomputes the hash and
compares. The salt makes identical passwords produce different hashes and
defeats precomputed rainbow tables. After login the server issues a random
session token (`secrets.token_hex(32)`) so the client can reconnect without
resending the password.

Limits worth discussing: SHA-256 is *fast*, so a stolen `users.json` can
still be attacked by guessing billions of passwords per second on a GPU.
Production systems use a deliberately slow hash (bcrypt, scrypt, Argon2)
and compare digests in constant time (`hmac.compare_digest`).

## How it works
- `server_v5.py`: WebSocket server on **ws://localhost:8766**; register,
  login, token login, user list, public and private messages, history in
  `chats.json`. `users.json` and `chats.json` are created on the first run
  and are git-ignored because they hold password hashes and messages.
- `client_v5.html`: login/register screen, then the chat (the optional
  ciphers from TP07 are still available).

## Run
Double-click `run.bat` or run `./run.sh`. It opens **two** clients:
register a different user in each, then chat publicly or privately.
