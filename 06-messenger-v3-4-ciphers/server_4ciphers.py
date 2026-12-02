#!/usr/bin/env python3
"""TP06 - WebSocket relay of the messenger with four ciphers, on ws://localhost:8763.

The server is a "dumb pipe": it forwards each encrypted message to every OTHER connected client.
It cannot decrypt (it has no key and no cipher code) and it forwards only three things: the cipher
name, the ciphertext and the time it received them. Anything else a client puts in a frame (a
plaintext, a key...) is dropped, so it can never reach the other clients.
Every frame received is printed: that log is the proof of what the server can see.
Same relay as TP05: only the port and the list of cipher names change (the server never runs a cipher).

Run:  python server_4ciphers.py          (--open also opens the sender and the receiver)
"""
import argparse
import asyncio
import json
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from websockets.asyncio.server import broadcast, serve
from websockets.exceptions import ConnectionClosed

HOST = "localhost"
PORT = 8763
MAX_FRAME = 64 * 1024  # bytes; websockets itself closes a client that sends more (close code 1009)
MAX_TEXT = 10_000      # characters of ciphertext: the same limit as the pages
CIPHERS = ("caesar", "vigenere", "substitution", "transposition")
PAGES = ("sender_4ciphers.html", "receiver_4ciphers.html")

clients = set()  # the open connections


def log(text):
    """One line per event. Everything the server learns ends up here, on purpose."""
    print(datetime.now().strftime("%H:%M:%S"), text, flush=True)


def check_frame(raw):
    """Turn a received frame into the message to relay, or raise ValueError with a friendly reason."""
    if isinstance(raw, bytes):
        raise ValueError("Binary frames are not accepted: send JSON text.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("The frame is not valid JSON.") from None
    if not isinstance(data, dict) or data.get("type") != "message":
        raise ValueError('Expected {"type": "message", "cipher": ..., "ciphertext": ...}.')
    cipher, text = data.get("cipher"), data.get("ciphertext")
    if cipher not in CIPHERS:
        raise ValueError("Unknown cipher: use one of " + ", ".join(CIPHERS) + ".")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The ciphertext is missing or empty.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"The message is too long ({MAX_TEXT} characters at most).")
    # Rebuild the message from the allowed fields only: nothing else is ever forwarded.
    return {"type": "message", "cipher": cipher, "ciphertext": text,
            "time": datetime.now().isoformat(timespec="seconds")}


def send_online_count():
    """Tell everyone how many clients are connected (the pages show it next to the status)."""
    broadcast(clients, json.dumps({"type": "online", "count": len(clients)}))


async def handler(ws):
    clients.add(ws)
    log(f"+ client connected ({len(clients)} online)")
    send_online_count()
    reason = "closed normally"
    try:
        async for raw in ws:
            shown = raw if isinstance(raw, str) else f"<{len(raw)} bytes>"
            log(f"< received: {shown[:200]}{'...' if len(shown) > 200 else ''}")
            try:
                message = check_frame(raw)
            except ValueError as err:
                log(f"  refused: {err}")
                await ws.send(json.dumps({"type": "error", "message": str(err)}))
                continue
            others = clients - {ws}
            # broadcast() does not wait and skips connections that are closing: a slow or vanished
            # client can neither block the sender nor break this loop.
            broadcast(others, json.dumps(message))
            log(f"> relayed to {len(others)} client(s)")
            await ws.send(json.dumps({"type": "sent", "delivered": len(others)}))
    except ConnectionClosed as closed:
        # The client vanished (tab closed, network cut) or sent a frame that was too big. The message says
        # which, e.g. "sent 1009 (message too big) frame exceeds limit of 65536 bytes; no close frame received".
        reason = str(closed)
    finally:
        clients.discard(ws)
        log(f"- client left ({reason}; {len(clients)} online)")
        send_online_count()


async def main(port=PORT, open_pages=False):
    try:
        server = await serve(handler, HOST, port, max_size=MAX_FRAME)
    except OSError as err:
        print(f"Cannot listen on port {port}: is the server already running in another window?")
        print(f"  (details: {err})")
        return 1
    async with server:
        log(f"Relay listening on ws://{HOST}:{port} - press Ctrl+C to stop")
        if open_pages:  # only now: the port answers, so the pages connect at once
            here = Path(__file__).resolve().parent
            for page in PAGES:
                webbrowser.open((here / page).as_uri())
        await server.serve_forever()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TP06 WebSocket relay (ws://localhost:%d)" % PORT)
    parser.add_argument("--open", action="store_true", help="open the sender and the receiver in the browser")
    parser.add_argument("--port", type=int, default=PORT, help="port to listen on (the tests use a free one)")
    args = parser.parse_args()
    # A message may contain Arabic or emoji: never crash on a console or log file that cannot show them.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        sys.exit(asyncio.run(main(args.port, args.open)))
    except KeyboardInterrupt:
        print("Server stopped.")
