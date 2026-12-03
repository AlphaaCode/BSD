#!/usr/bin/env python3
"""TP08 - Messenger v5: accounts on ws://localhost:8766.

New in this TP: you must have an account to chat. The server
  - stores each account in users.json with a salted PBKDF2 hash of the password (see accounts.py), never
    the password itself; the file is always written in one piece (no half-written file after a crash);
  - after a login, gives the page a random session token: the page keeps it for the tab (sessionStorage)
    and sends it back after a refresh or a reconnection instead of the password;
  - relays encrypted messages to everyone ("global") or to one person (private message), and keeps them in
    chats.json. It has no key: it only ever sees and stores ciphertext.
Every frame received is printed, passwords replaced by ***: the log shows what the server can see.

Run:  python server_v5.py          (--open also opens two chat windows)
"""
import argparse
import asyncio
import json
import re
import secrets
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from websockets.asyncio.server import broadcast, serve
from websockets.exceptions import ConnectionClosed

import accounts

HOST = "localhost"
PORT = 8766
MAX_FRAME = 64 * 1024  # bytes; websockets itself closes a client that sends more (close code 1009)
MAX_TEXT = 10_000      # characters of ciphertext: the same limit as the page
HISTORY = 100          # messages sent back when a conversation is opened
CIPHERS = ("caesar", "vigenere", "substitution", "transposition")  # no "none": plaintext is refused
HERE = Path(__file__).resolve().parent
USERS_FILE = HERE / "users.json"
CHATS_FILE = HERE / "chats.json"
PAGES = ("client_v5.html", "client_v5.html")
WRONG_LOGIN = "Wrong username or password."  # same text for both cases: do not tell which one was wrong
COLOR = re.compile(r"#[0-9a-fA-F]{6}")

users = {}     # username -> {"password": {...}, "profile": {...}}   (= users.json)
chats = []     # every message, ciphertext only                       (= chats.json)
sessions = {}  # token -> username. In memory only: restarting the server logs everybody out.
online = {}    # open connection -> (username, token) once logged in


def log(text):
    """One line per event. Everything the server learns ends up here, on purpose (except passwords)."""
    print(datetime.now().strftime("%H:%M:%S"), text, flush=True)


def shown(raw):
    """What the log shows of a received frame: all of it, except the password, replaced by ***."""
    try:
        data = json.loads(raw)
    except ValueError:
        return repr(raw[:200])
    if isinstance(data, dict) and "password" in data:
        data = {**data, "password": "***"}
    return json.dumps(data, ensure_ascii=False)[:300]


def read_frame(raw):
    """A received frame as a dict with a "type", or ValueError."""
    if isinstance(raw, bytes):
        raise ValueError("Binary frames are not accepted: send JSON text.")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ValueError("The frame is not valid JSON.") from None
    if not isinstance(data, dict) or not isinstance(data.get("type"), str):
        raise ValueError('Every frame needs a "type".')
    return data


def check_message(data, sender):
    """The message to store and relay, rebuilt from the allowed fields only (sender and time come from the
    server: a page cannot pretend to be somebody else). ValueError if something is wrong."""
    target, cipher, text = data.get("target"), data.get("cipher"), data.get("ciphertext")
    if target != "global":
        target = accounts.find(users, target) if isinstance(target, str) else None
        if target is None:
            raise ValueError("Unknown recipient: choose someone from the list.")
    if cipher not in CIPHERS:
        raise ValueError("Unknown cipher: use one of " + ", ".join(CIPHERS) + ".")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The ciphertext is missing or empty.")
    if len(text) > MAX_TEXT:
        raise ValueError(f"The message is too long ({MAX_TEXT} characters at most).")
    return {"type": "message", "sender": sender, "target": target, "cipher": cipher, "ciphertext": text,
            "time": datetime.now().isoformat(timespec="seconds")}


def check_profile(raw):
    """A profile change: display name (a label, not unique: the page always shows the @username too),
    a short bio and a colour. Anything else is refused."""
    if not isinstance(raw, dict) or set(raw) != {"display_name", "bio", "color"}:
        raise ValueError("A profile has exactly: display_name, bio, color.")
    name, bio, color = raw["display_name"], raw["bio"], raw["color"]
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 30 or not name.isprintable():
        raise ValueError("The display name must have 1 to 30 visible characters.")
    if not isinstance(bio, str) or len(bio) > 80 or not bio.isprintable():
        raise ValueError("The bio must have 80 visible characters at most.")
    if not isinstance(color, str) or not COLOR.fullmatch(color):
        raise ValueError("The colour must look like #22d3ee.")
    return {"display_name": name.strip(), "bio": bio.strip(), "color": color.lower()}


def in_conversation(message, name, target):
    """Is this stored message part of the conversation of `name` with `target` ("global" = everyone)?"""
    if target == "global":
        return message.get("target") == "global"
    return message.get("target") != "global" and {message.get("sender"), message.get("target")} == {name, target}


def connections_of(*names):
    return [ws for ws, (name, _) in online.items() if name in names]


def send_users():
    """Tell every logged-in page who is online, with their profile."""
    names = sorted({name for name, _ in online.values()}, key=str.casefold)
    people = [{"username": name, **users[name]["profile"]} for name in names]
    broadcast(list(online), json.dumps({"type": "users", "users": people}, ensure_ascii=False))


async def reply(ws, frame):
    await ws.send(json.dumps(frame, ensure_ascii=False))


async def register(ws, data):
    name = accounts.check_username(data.get("username"), users)
    password = accounts.check_new_password(data.get("password"))
    # PBKDF2 takes about half a second: done in a thread, so the other clients are not frozen meanwhile.
    entry = await asyncio.to_thread(accounts.hash_password, password)
    accounts.check_username(name, users)  # again: someone may have taken the name during that half second
    users[name] = {"password": entry, "profile": {"display_name": name, "bio": "", "color": "#22d3ee"}}
    accounts.write_json_atomic(USERS_FILE, users)
    log(f"* new account: {name}")
    await reply(ws, {"type": "registered", "username": name})


async def login(ws, data):
    name, password = data.get("username"), data.get("password")
    found = accounts.find(users, name) if isinstance(name, str) else None
    if found is None or not isinstance(password, str) or len(password) > accounts.MAX_PASSWORD:
        raise ValueError(WRONG_LOGIN)
    if not await asyncio.to_thread(accounts.check_password, users[found], password):
        log(f"! wrong password for {found}")
        raise ValueError(WRONG_LOGIN)
    if accounts.needs_upgrade(users[found]):
        # Old SHA-256 entry (or too few rounds): we know the password right now, so store a PBKDF2 hash instead.
        # The slow hash runs in a thread; `users` is changed here, in the server loop, so a save running at
        # the same time can never catch the account halfway through the change.
        entry = await asyncio.to_thread(accounts.hash_password, password)
        accounts.upgrade(users[found], entry)
        accounts.write_json_atomic(USERS_FILE, users)
        log(f"* password hash of {found} upgraded to PBKDF2")
    token = secrets.token_urlsafe(32)  # 256 random bits: impossible to guess
    sessions[token] = found
    await start_session(ws, found, token)


async def resume(ws, data):
    """Log in again with the token of an earlier login (page refreshed, connection lost)."""
    token = data.get("token")
    name = sessions.get(token) if isinstance(token, str) else None
    if name is None:
        raise ValueError("Your session has ended (the server restarted?): please log in again.")
    await start_session(ws, name, token)


async def start_session(ws, name, token):
    online[ws] = (name, token)
    log(f"* {name} logged in ({len(online)} logged in)")
    await reply(ws, {"type": "welcome", "username": name, "token": token, "profile": users[name]["profile"]})
    send_users()


async def handle(ws, data):
    kind = data["type"]
    if kind == "register":
        return await register(ws, data)
    if kind == "login":
        return await login(ws, data)
    if kind == "resume":
        return await resume(ws, data)
    if ws not in online:
        raise ValueError("Please log in first.")
    name, token = online[ws]
    if kind == "logout":
        sessions.pop(token, None)  # the token is now useless, even if someone copied it
        same_tab = [c for c, (_, t) in online.items() if t == token]  # a duplicated tab shares the token
        for c in same_tab:
            del online[c]
        broadcast(same_tab, json.dumps({"type": "logged_out"}))
        log(f"* {name} logged out")
        send_users()
    elif kind == "message":
        message = check_message(data, name)
        chats.append(message)
        accounts.write_json_atomic(CHATS_FILE, chats)  # ponytail: rewrites the whole file, fine for a TP
        to = list(online) if message["target"] == "global" else connections_of(name, message["target"])
        broadcast(to, json.dumps(message, ensure_ascii=False))
        log(f"> relayed to {len(to)} connection(s)")
    elif kind == "history":
        target = data.get("target")
        if target != "global":
            target = accounts.find(users, target) if isinstance(target, str) else None
            if target is None:
                raise ValueError("Unknown conversation.")
        mine = [m for m in chats if in_conversation(m, name, target)]
        await reply(ws, {"type": "history", "target": target, "messages": mine[-HISTORY:]})
    elif kind == "profile":
        users[name]["profile"] = check_profile(data.get("profile"))
        accounts.write_json_atomic(USERS_FILE, users)
        await reply(ws, {"type": "profile", "profile": users[name]["profile"]})
        send_users()
    else:
        raise ValueError(f'Unknown frame type "{kind}".')


async def handler(ws):
    log(f"+ new connection ({len(online)} logged in)")
    reason = "closed"
    try:
        async for raw in ws:
            who = online[ws][0] if ws in online else "guest"
            log(f"< from {who}: {shown(raw)}")
            data = None
            try:
                data = read_frame(raw)
                await handle(ws, data)
            except ValueError as err:
                log(f"  refused: {err}")
                await reply(ws, {"type": "error", "about": data["type"] if data else "frame", "message": str(err)})
    except ConnectionClosed as closed:
        reason = str(closed)
    finally:
        was = online.pop(ws, None)
        log(f"- connection closed ({reason}){' - ' + was[0] + ' left' if was else ''}")
        if was:
            send_users()


async def main(port=PORT, open_pages=False):
    global users, chats
    try:
        users = accounts.read_json(USERS_FILE, {})
        chats = accounts.read_json(CHATS_FILE, [])
    except ValueError as err:
        print(f"{err} Nothing was overwritten: repair or move the file, then start again.")
        return 1
    sessions.clear()
    online.clear()
    try:
        server = await serve(handler, HOST, port, max_size=MAX_FRAME)
    except OSError as err:
        print(f"Cannot listen on port {port}: is the server already running in another window?")
        print(f"  (details: {err})")
        return 1
    async with server:
        log(f"Messenger v5 listening on ws://{HOST}:{port} - {len(users)} account(s) - press Ctrl+C to stop")
        if open_pages:  # only now: the port answers, so the pages connect at once
            for page in PAGES:
                webbrowser.open((HERE / page).as_uri())
        await server.serve_forever()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TP08 messenger with accounts (ws://localhost:%d)" % PORT)
    parser.add_argument("--open", action="store_true", help="open two chat windows")
    parser.add_argument("--port", type=int, default=PORT, help="port to listen on (the tests use a free one)")
    args = parser.parse_args()
    # A username or a message may contain Arabic or emoji: never crash on a console that cannot show them.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        sys.exit(asyncio.run(main(args.port, args.open)))
    except KeyboardInterrupt:
        print("Server stopped.")
