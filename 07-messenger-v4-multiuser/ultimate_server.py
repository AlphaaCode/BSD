#!/usr/bin/env python3
"""TP07 - group chat relay on ws://localhost:8764.

Everybody connected is in the same room. The server relays each encrypted message to EVERY client,
the sender included (seeing its own message come back means the server really got it). It adds the
sender's name and the time; it has no key and runs no cipher.
Because it relays to everyone, anybody who connects receives everything: hacker_bot.html is such a
client, and receives exactly what the chat pages receive. Every frame received is printed: the log
shows what the server (and so any spy on the relay) can see.

Run:  python ultimate_server.py          (--open also opens two chat windows and the hacker page)
"""
import argparse
import asyncio
import itertools
import json
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from websockets.asyncio.server import broadcast, serve
from websockets.exceptions import ConnectionClosed

HOST = "localhost"
PORT = 8764
MAX_FRAME = 64 * 1024  # bytes; websockets itself closes a client that sends more (close code 1009)
MAX_TEXT = 10_000      # characters of ciphertext: the same limit as the pages
MAX_NAME = 20
CIPHERS = ("caesar", "vigenere", "substitution", "transposition")
PAGES = ("ultimate_messenger.html", "ultimate_messenger.html", "hacker_bot.html")

names = {}                     # open connection -> the name shown to the others
numbers = itertools.count(1)   # User1, User2, ... until the person picks a name


def log(text):
    """One line per event. Everything the server learns ends up here, on purpose."""
    print(datetime.now().strftime("%H:%M:%S"), text, flush=True)


def check_frame(raw):
    """Turn a received frame into {"type": "message" | "name" | "typing", ...} or raise ValueError."""
    if isinstance(raw, bytes):
        raise ValueError("Binary frames are not accepted: send JSON text.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("The frame is not valid JSON.") from None
    kind = data.get("type") if isinstance(data, dict) else None
    if kind == "typing":
        return {"type": "typing"}
    if kind == "name":
        return {"type": "name", "name": data.get("name")}
    if kind != "message":
        raise ValueError('Expected a "message", "name" or "typing" frame.')
    cipher, text = data.get("cipher"), data.get("ciphertext")
    if cipher not in CIPHERS:
        raise ValueError("Unknown cipher: use one of " + ", ".join(CIPHERS) + ".")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The ciphertext is missing or empty.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"The message is too long ({MAX_TEXT} characters at most).")
    # Only these fields go on: a plaintext or a key put in the frame by a buggy client is dropped here.
    return {"type": "message", "cipher": cipher, "ciphertext": text}


def check_name(raw, taken):
    """A clean name, or ValueError. `taken` = the names of the OTHER people connected."""
    if not isinstance(raw, str):
        raise ValueError("The name must be text.")
    name = " ".join(raw.split())  # no spaces at the ends, no tabs or line breaks, single spaces
    if not name:
        raise ValueError("Please choose a name.")
    if len(name) > MAX_NAME:
        raise ValueError(f"The name is too long ({MAX_NAME} characters at most).")
    if not name.isprintable():
        raise ValueError("The name contains invisible characters.")
    # casefold(): "Alice" and "ALICE" would look like the same person in the chat
    if name.casefold() in (other.casefold() for other in taken):
        raise ValueError(f'"{name}" is already used by someone connected.')
    return name


def announce(text):
    """Tell everyone what happened (join, leave, new name) and who is connected now."""
    log("* " + text)
    users = sorted(names.values(), key=str.casefold)
    broadcast(names, json.dumps({"type": "system", "text": text, "users": users}))


async def handler(ws):
    names[ws] = f"User{next(numbers)}"
    log(f"+ {names[ws]} connected ({len(names)} online)")
    await ws.send(json.dumps({"type": "welcome", "name": names[ws]}))
    announce(f"{names[ws]} joined the chat")
    reason = "closed normally"
    try:
        async for raw in ws:
            shown = raw if isinstance(raw, str) else f"<{len(raw)} bytes>"
            log(f"< from {names[ws]}: {shown[:200]}{'...' if len(shown) > 200 else ''}")
            frame = None
            try:
                frame = check_frame(raw)
                if frame["type"] == "name":
                    new_name = check_name(frame["name"], [n for c, n in names.items() if c is not ws])
            except ValueError as err:
                log(f"  refused: {err}")
                # "about" tells the page which request failed: a name, a message, or an unreadable frame.
                about = frame["type"] if frame else "frame"
                await ws.send(json.dumps({"type": "error", "about": about, "message": str(err)}))
                continue
            if frame["type"] == "message":
                # The sender is the name of THIS connection: a client cannot pretend to be someone else
                # who is connected (but anyone can pick a free name: no passwords before TP08).
                out = {**frame, "sender": names[ws], "time": datetime.now().isoformat(timespec="seconds")}
                broadcast(names, json.dumps(out))
                log(f"> relayed to {len(names)} client(s)")
            elif frame["type"] == "name":
                old, names[ws] = names[ws], new_name
                await ws.send(json.dumps({"type": "welcome", "name": new_name}))
                if old != new_name:
                    announce(f"{old} is now called {new_name}")
            else:  # typing: tell the others, nothing else
                broadcast([c for c in names if c is not ws], json.dumps({"type": "typing", "sender": names[ws]}))
    except ConnectionClosed as closed:
        # Tab closed, network cut, or a frame too big ("sent 1009 (message too big)...").
        reason = str(closed)
    finally:
        name = names.pop(ws)
        log(f"- {name} left ({reason}; {len(names)} online)")
        announce(f"{name} left the chat")


async def main(port=PORT, open_pages=False):
    try:
        server = await serve(handler, HOST, port, max_size=MAX_FRAME)
    except OSError as err:
        print(f"Cannot listen on port {port}: is the server already running in another window?")
        print(f"  (details: {err})")
        return 1
    async with server:
        log(f"Group chat relay listening on ws://{HOST}:{port} - press Ctrl+C to stop")
        if open_pages:  # only now: the port answers, so the pages connect at once
            here = Path(__file__).resolve().parent
            for page in PAGES:
                webbrowser.open((here / page).as_uri())
        await server.serve_forever()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TP07 group chat relay (ws://localhost:%d)" % PORT)
    parser.add_argument("--open", action="store_true", help="open two chat windows and the hacker page")
    parser.add_argument("--port", type=int, default=PORT, help="port to listen on (the tests use a free one)")
    args = parser.parse_args()
    # A message or a name may contain Arabic or emoji: never crash on a console that cannot show them.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        sys.exit(asyncio.run(main(args.port, args.open)))
    except KeyboardInterrupt:
        print("Server stopped.")
