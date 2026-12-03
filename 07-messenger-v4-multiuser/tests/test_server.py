"""Relay tests for TP07 (group chat): a real server on a free port and real WebSocket clients.

Each test starts its own server on 127.0.0.1 with port 0 (the system picks a free port), so the tests
never touch the real port 8764 and can run while the chat is open.
"""
import asyncio
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

import ultimate_server as server

HERE = Path(__file__).resolve().parent.parent


class Relay:
    """`async with Relay() as r:` starts the TP07 handler on a free port and records its log lines."""

    async def __aenter__(self):
        self.log = []
        self._saved_log = server.log
        server.log = self.log.append  # what the server prints = what the server sees
        server.names.clear()
        server.numbers = iter(range(1, 1000))  # User1, User2... in every test
        self.srv = await serve(server.handler, "127.0.0.1", 0, max_size=server.MAX_FRAME)
        self.url = "ws://127.0.0.1:%d" % self.srv.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *exc):
        self.srv.close()
        await self.srv.wait_closed()
        server.log = self._saved_log

    def text(self):
        return "\n".join(self.log)


async def next_frame(ws, *types, timeout=2):
    """Next frame of one of the given types (other frames in between are skipped)."""
    while True:
        frame = json.loads(await asyncio.wait_for(ws.recv(), timeout))
        if frame["type"] in types:
            return frame


async def announcement(ws, text):
    """The "system" frame with this text (earlier announcements still queued are skipped)."""
    while True:
        frame = await next_frame(ws, "system")
        if frame["text"] == text:
            return frame


async def nothing_of_type(ws, kind, wait=0.3):
    try:
        await next_frame(ws, kind, timeout=wait)
        return False
    except asyncio.TimeoutError:
        return True


async def join(url, name=None):
    """Connect, and pick a name if one is given. Returns the connection once the server has answered."""
    ws = await connect(url)
    await next_frame(ws, "welcome")
    if name:
        await ws.send(json.dumps({"type": "name", "name": name}))
        assert (await next_frame(ws, "welcome", "error"))["type"] == "welcome"
    return ws


def msg(ciphertext, cipher="caesar", **extra):
    # ensure_ascii=False: send é or Arabic as real UTF-8, like the browser's JSON.stringify
    return json.dumps({"type": "message", "cipher": cipher, "ciphertext": ciphertext, **extra}, ensure_ascii=False)


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


# ---------- relaying ----------

def test_a_message_goes_to_everyone_sender_included_with_the_sender_name():
    async def scenario():
        async with Relay() as r:
            alice, bob, spy = await join(r.url, "Alice"), await join(r.url, "Bob"), await join(r.url)
            await alice.send(msg("KHOOR"))
            for ws in (alice, bob, spy):  # the spy is just one more client: it gets the same frame
                got = await next_frame(ws, "message")
                assert sorted(got) == ["cipher", "ciphertext", "sender", "time", "type"]
                assert (got["sender"], got["cipher"], got["ciphertext"]) == ("Alice", "caesar", "KHOOR")
            for ws in (alice, bob, spy):
                await ws.close()
    run(scenario())


def test_plaintext_and_key_put_in_a_frame_never_reach_the_others():
    async def scenario():
        async with Relay() as r:
            alice, spy = await join(r.url, "Alice"), await join(r.url)
            await alice.send(msg("KHOOR", original="HELLO", key="3", sender="Admin", time="yesterday"))
            got = await next_frame(spy, "message")
            assert "HELLO" not in json.dumps(got) and '"key"' not in json.dumps(got)
            assert got["sender"] == "Alice"           # cannot pretend to be "Admin"
            assert got["time"] != "yesterday"         # the server's clock, not the client's
            assert "HELLO" in r.text()                # the log is honest: it shows what arrived
            await alice.close(); await spy.close()
    run(scenario())


def test_the_log_of_a_normal_chat_contains_ciphertext_only():
    # ultimate_messenger.html sends {"type","cipher","ciphertext"} (frames captured in Chrome, see README)
    async def scenario():
        async with Relay() as r:
            alice, bob = await join(r.url, "Alice"), await join(r.url, "Bob")
            await alice.send(msg("KHOOR"))
            await next_frame(bob, "message")
            await bob.send(msg("CEXCBYG L P'CFFG", cipher="vigenere"))
            await next_frame(alice, "message")
            await alice.close(); await bob.close()
        log = r.text()
        assert "KHOOR" in log and "CEXCBYG L P'CFFG" in log
        for secret in ("HELLO", "ATTAQUE", "CLE"):
            assert secret not in log
    run(scenario())


def test_the_four_ciphers_and_unicode_are_relayed_unchanged():
    async def scenario():
        async with Relay() as r:
            alice, bob = await join(r.url, "Alice"), await join(r.url, "Bob")
            for cipher, text in [("caesar", "Fdié ع 🙂"), ("vigenere", "JPPNZ"), ("substitution", "EINND"),
                                 ("transposition", "EVLNACDTESEAROFODEECWIREE")]:
                await alice.send(msg(text, cipher=cipher))
                got = await next_frame(bob, "message")
                assert (got["cipher"], got["ciphertext"]) == (cipher, text)
            await alice.close(); await bob.close()
    run(scenario())


# ---------- names, join and leave ----------

def test_join_rename_and_leave_are_announced_with_the_list_of_users():
    async def scenario():
        async with Relay() as r:
            a = await connect(r.url)
            assert (await next_frame(a, "welcome"))["name"] == "User1"
            assert await next_frame(a, "system") == {"type": "system", "text": "User1 joined the chat", "users": ["User1"]}
            b = await join(r.url)
            assert (await next_frame(a, "system"))["users"] == ["User1", "User2"]
            await a.send(json.dumps({"type": "name", "name": "  Alice   Martin "}))
            assert (await next_frame(a, "welcome"))["name"] == "Alice Martin"  # spaces cleaned
            sysmsg = await announcement(b, "User1 is now called Alice Martin")
            assert sysmsg["users"] == ["Alice Martin", "User2"]
            await b.close()
            assert (await announcement(a, "User2 left the chat"))["users"] == ["Alice Martin"]
            await a.close()
    run(scenario())


@pytest.mark.parametrize("name, reason", [
    ("", "choose a name"),
    ("   \t\n ", "choose a name"),
    ("A" * 21, "too long"),
    ("bad\x00name", "invisible"),
    ("Bob​", "invisible"),   # zero-width space: would look exactly like "Bob"
    (None, "must be text"),
    (42, "must be text"),
    (["Alice"], "must be text"),
    ("bob", "already used"),      # Bob is connected; the case does not matter
])
def test_bad_names_are_refused_and_the_old_name_is_kept(name, reason):
    async def scenario():
        async with Relay() as r:
            a, bob = await join(r.url), await join(r.url, "Bob")
            await a.send(json.dumps({"type": "name", "name": name}))
            err = await next_frame(a, "error")
            assert err["about"] == "name" and reason in err["message"]
            await a.send(msg("STILL ME"))
            assert (await next_frame(bob, "message"))["sender"] == "User1"
            await a.close(); await bob.close()
    run(scenario())


def test_html_in_a_name_is_just_text_for_the_server():
    # The pages show names with textContent; the server simply passes them on.
    async def scenario():
        async with Relay() as r:
            a = await join(r.url, "<b>Eve</b>")
            await a.send(msg("X"))
            assert (await next_frame(a, "message"))["sender"] == "<b>Eve</b>"
            await a.close()
    run(scenario())


def test_a_name_is_free_again_once_its_owner_left():
    async def scenario():
        async with Relay() as r:
            a = await join(r.url, "Alice")
            await a.close()
            await asyncio.sleep(0.1)
            b = await join(r.url, "Alice")  # no error
            await b.close()
    run(scenario())


# ---------- typing ----------

def test_typing_goes_to_the_others_with_the_name_only():
    async def scenario():
        async with Relay() as r:
            alice, bob = await join(r.url, "Alice"), await join(r.url, "Bob")
            await alice.send(json.dumps({"type": "typing", "text": "secret draft", "x": "<b>"}))
            assert await next_frame(bob, "typing") == {"type": "typing", "sender": "Alice"}
            assert await nothing_of_type(alice, "typing")
            await alice.close(); await bob.close()
    run(scenario())


# ---------- bad input ----------

@pytest.mark.parametrize("frame, about, reason", [
    ("not json at all", "frame", "not valid JSON"),
    ("[1, 2]", "frame", "Expected"),
    ('{"type": "encrypted_message", "encrypted": "x"}', "frame", "Expected"),
    ('{"type": "message", "cipher": "rot13", "ciphertext": "x"}', "frame", "Unknown cipher"),
    ('{"type": "message", "cipher": "caesar", "ciphertext": "  "}', "frame", "missing or empty"),
    (msg("A" * (server.MAX_TEXT + 1)), "frame", "too long"),
    (b"\x00\x01", "frame", "Binary"),
])
def test_bad_frames_get_a_clear_error_and_the_connection_stays_usable(frame, about, reason):
    async def scenario():
        async with Relay() as r:
            a, b = await join(r.url), await join(r.url)
            await a.send(frame)
            err = await next_frame(a, "error")
            assert (err["about"], reason in err["message"]) == (about, True)
            assert await nothing_of_type(b, "message")
            await a.send(msg("KHOOR"))
            assert (await next_frame(b, "message"))["ciphertext"] == "KHOOR"
            await a.close(); await b.close()
    run(scenario())


def test_a_huge_frame_closes_only_that_client_and_the_others_are_told():
    async def scenario():
        async with Relay() as r:
            a, b = await join(r.url, "Alice"), await join(r.url, "Bob")
            big = await connect(r.url, max_size=None)
            await next_frame(big, "welcome")
            await big.send(msg("A" * (server.MAX_FRAME + 10)))
            with pytest.raises(ConnectionClosed):
                while True:
                    await asyncio.wait_for(big.recv(), 2)
            assert big.close_code == 1009
            assert (await announcement(a, "User3 left the chat"))["users"] == ["Alice", "Bob"]
            await a.send(msg("STILL WORKING"))
            assert (await next_frame(b, "message"))["ciphertext"] == "STILL WORKING"
            await a.close(); await b.close()
        assert any("1009 (message too big)" in line for line in r.log)
    run(scenario())


def test_a_client_vanishing_mid_send_does_not_break_the_room():
    async def scenario():
        async with Relay() as r:
            a, c = await join(r.url, "Alice"), await join(r.url, "Carol")
            b = await join(r.url, "Bob")
            for i in range(50):
                await a.send(msg("M%d" % i))
                if i == 10:
                    b.transport.abort()  # Bob disappears without a closing handshake
            received = [(await next_frame(c, "message"))["ciphertext"] for _ in range(50)]
            assert received == ["M%d" % i for i in range(50)]
            assert (await announcement(c, "Bob left the chat"))["users"] == ["Alice", "Carol"]
            await a.close(); await c.close()
    run(scenario())


def test_check_frame_keeps_only_the_allowed_fields():
    assert server.check_frame(msg("KHOOR", key="3")) == {"type": "message", "cipher": "caesar", "ciphertext": "KHOOR"}
    assert server.check_frame('{"type": "typing", "text": "draft"}') == {"type": "typing"}


# ---------- start-up ----------

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_port_already_in_use_gives_a_friendly_message(capsys):
    async def scenario():
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            server.HOST, saved = "127.0.0.1", server.HOST
            try:
                return await server.main(busy.getsockname()[1])
            finally:
                server.HOST = saved
    assert run(scenario()) == 1
    assert "already running" in capsys.readouterr().out


def test_open_flag_opens_two_chats_and_the_hacker_once_the_port_answers(monkeypatch):
    opened = []
    monkeypatch.setattr(server.webbrowser, "open", opened.append)
    monkeypatch.setattr(server, "log", lambda text: None)

    async def scenario():
        port = free_port()
        task = asyncio.create_task(server.main(port, open_pages=True))
        await asyncio.sleep(0.5)
        async with connect("ws://localhost:%d" % port):
            pass
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    run(scenario())
    assert [u.rsplit("/", 1)[1] for u in opened] == ["ultimate_messenger.html", "ultimate_messenger.html", "hacker_bot.html"]


def test_the_real_script_survives_arabic_in_a_log_that_cannot_show_it():
    port = free_port()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env["PYTHONIOENCODING"] = "cp1252"  # like a Windows log file
    proc = subprocess.Popen([sys.executable, str(HERE / "ultimate_server.py"), "--port", str(port)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    try:
        async def scenario():
            for _ in range(50):  # wait until the port answers
                try:
                    a = await join("ws://localhost:%d" % port, "مريم")
                    await a.send(msg("مرحبا 🙂"))
                    got = (await next_frame(a, "message"))["ciphertext"]
                    await a.close()
                    return got
                except OSError:
                    await asyncio.sleep(0.1)
        assert run(scenario()) == "مرحبا 🙂"
        assert proc.poll() is None
    finally:
        proc.terminate()
        output = proc.communicate(timeout=5)[0].decode("cp1252")
    assert "\\u0645" in output
