"""Relay tests for TP06 (same relay as TP05, with four cipher names and port 8763).
A real server on a free port and real WebSocket clients (no browser needed).

Each test starts its own server on 127.0.0.1 with port 0 (the system picks a free port), so the tests
never touch the real port 8763 and can run while the messenger is open.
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

import server_4ciphers as server

HERE = Path(__file__).resolve().parent.parent


class Relay:
    """`async with Relay() as r:` starts the TP06 handler on a free port and records its log lines."""

    async def __aenter__(self):
        self.log = []
        self._saved_log = server.log
        server.log = self.log.append  # what the server prints = what the server sees
        server.clients.clear()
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
    """Next frame of one of the given types (the "online" counters in between are skipped)."""
    while True:
        frame = json.loads(await asyncio.wait_for(ws.recv(), timeout))
        if frame["type"] in types:
            return frame


async def nothing_of_type(ws, kind, wait=0.3):
    """True if no frame of this type arrives within `wait` seconds."""
    try:
        await next_frame(ws, kind, timeout=wait)
        return False
    except asyncio.TimeoutError:
        return True


def msg(ciphertext, cipher="caesar", **extra):
    # ensure_ascii=False: send é or Arabic as real UTF-8, like the browser's JSON.stringify (not as é)
    return json.dumps({"type": "message", "cipher": cipher, "ciphertext": ciphertext, **extra}, ensure_ascii=False)


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


# ---------- relaying ----------

def test_message_goes_to_every_other_client_but_not_back_to_the_sender():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b, connect(r.url) as c:
                await asyncio.sleep(0.1)
                await a.send(msg("KHOOR"))
                assert (await next_frame(a, "sent"))["delivered"] == 2
                for other in (b, c):
                    got = await next_frame(other, "message")
                    assert (got["cipher"], got["ciphertext"]) == ("caesar", "KHOOR")
                assert await nothing_of_type(a, "message")
    run(scenario())


def test_only_cipher_ciphertext_and_time_are_forwarded():
    # A buggy client (like the original page) also sends the plaintext and the key: the server receives
    # them (its log shows it), but it rebuilds the message, so they never reach the other clients.
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b:
                await a.send(msg("KHOOR", original="HELLO", key="3", html="<b>x</b>"))
                got = await next_frame(b, "message")
                assert sorted(got) == ["cipher", "ciphertext", "time", "type"]
                assert "HELLO" not in json.dumps(got) and '"key"' not in json.dumps(got)
                assert "HELLO" in r.text()  # the log is honest: it shows everything that arrived
    run(scenario())


def test_the_server_log_shows_exactly_what_a_correct_client_sends_ciphertext_only():
    # sender_4ciphers.html sends {"type","cipher","ciphertext"} (checked in the browser too, see README):
    # for HELLO + 3 the server sees KHOOR and nothing else.
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b:
                await a.send(msg("KHOOR"))
                await next_frame(b, "message")
                await a.send(msg("CEXCBYG L P'CFFG", cipher="vigenere"))
                await next_frame(b, "message")
        log = r.text()
        assert "KHOOR" in log and "CEXCBYG L P'CFFG" in log
        for secret in ("HELLO", "ATTAQUE", "CLE"):
            assert secret not in log
    run(scenario())


def test_the_four_ciphers_are_relayed():
    # Ciphertexts of "HELLO" (and the ZEBRAS example) with the keys of the pages.
    examples = {"caesar": "KHOOR", "vigenere": "JPPNZ", "substitution": "EINND",
                "transposition": "EVLNACDTESEAROFODEECWIREE"}

    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b:
                for cipher, text in examples.items():
                    await a.send(msg(text, cipher=cipher))
                    got = await next_frame(b, "message")
                    assert (got["cipher"], got["ciphertext"]) == (cipher, text)
    run(scenario())


def test_arabic_and_accents_are_relayed_unchanged():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b:
                await a.send(msg("Fdié ع 🙂"))
                assert (await next_frame(b, "message"))["ciphertext"] == "Fdié ع 🙂"
    run(scenario())


# ---------- bad input ----------

@pytest.mark.parametrize("frame, reason", [
    ("not json at all", "not valid JSON"),
    ("[1, 2]", "Expected"),
    ('"hello"', "Expected"),
    ('{"type": "chat", "cipher": "caesar", "ciphertext": "x"}', "Expected"),
    ('{"type": "message", "ciphertext": "x"}', "Unknown cipher"),
    ('{"type": "message", "cipher": "rot13", "ciphertext": "x"}', "Unknown cipher"),
    ('{"type": "message", "cipher": "caesar"}', "missing or empty"),
    ('{"type": "message", "cipher": "caesar", "ciphertext": "   "}', "missing or empty"),
    ('{"type": "message", "cipher": "caesar", "ciphertext": 42}', "missing or empty"),
    (msg("A" * (server.MAX_TEXT + 1)), "too long"),
    (b"\x00\x01binary", "Binary"),
])
def test_bad_frames_get_a_clear_error_and_the_connection_stays_usable(frame, reason):
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b:
                await a.send(frame)
                err = await next_frame(a, "error")
                assert reason in err["message"]
                assert await nothing_of_type(b, "message")  # nothing relayed
                await a.send(msg("KHOOR"))                 # same connection still works
                assert (await next_frame(b, "message"))["ciphertext"] == "KHOOR"
    run(scenario())


def test_a_huge_frame_closes_only_that_client():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as b, connect(r.url, max_size=None) as big:
                await big.send(msg("A" * (server.MAX_FRAME + 10)))
                with pytest.raises(ConnectionClosed):
                    await asyncio.wait_for(big.recv(), 2)
                    await asyncio.wait_for(big.recv(), 2)
                assert big.close_code == 1009  # "message too big"
                await a.send(msg("STILL WORKING"))
                assert (await next_frame(b, "message"))["ciphertext"] == "STILL WORKING"
                assert (await next_frame(a, "sent"))["delivered"] == 1
        assert any("1009 (message too big)" in line for line in r.log)
    run(scenario())


def test_a_client_vanishing_mid_send_does_not_break_the_relay():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a, connect(r.url) as c:
                b = await connect(r.url)
                await asyncio.sleep(0.1)
                for i in range(50):
                    await a.send(msg("M%d" % i))
                    if i == 10:
                        b.transport.abort()  # B disappears without a closing handshake, mid-stream
                received = [(await next_frame(c, "message"))["ciphertext"] for _ in range(50)]
                assert received == ["M%d" % i for i in range(50)]  # C got everything, in order
                acks = [await next_frame(a, "sent") for _ in range(50)]
                assert len(acks) == 50 and acks[0]["delivered"] == 2
                await asyncio.sleep(0.3)  # the server notices the broken connection and forgets it
                await a.send(msg("AFTER"))
                assert (await next_frame(a, "sent"))["delivered"] == 1
        assert sum("client left" in line for line in r.log) >= 1
    run(scenario())


def test_disconnect_and_reconnect():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a:
                b = await connect(r.url)
                await b.close()
                await asyncio.sleep(0.1)
                await a.send(msg("NOBODY"))
                assert (await next_frame(a, "sent"))["delivered"] == 0  # the page then says "not delivered"
                async with connect(r.url) as b2:  # the receiver comes back
                    await asyncio.sleep(0.1)
                    await a.send(msg("BACK"))
                    assert (await next_frame(b2, "message"))["ciphertext"] == "BACK"
    run(scenario())


def test_online_counter_follows_connections():
    async def scenario():
        async with Relay() as r:
            async with connect(r.url) as a:
                assert (await next_frame(a, "online"))["count"] == 1
                async with connect(r.url):
                    assert (await next_frame(a, "online"))["count"] == 2
                assert (await next_frame(a, "online"))["count"] == 1
    run(scenario())


# ---------- check_frame on its own ----------

def test_check_frame_keeps_only_the_allowed_fields():
    out = server.check_frame(msg("KHOOR", key="3", original="HELLO"))
    assert sorted(out) == ["cipher", "ciphertext", "time", "type"]
    assert out["ciphertext"] == "KHOOR"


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
            port = busy.getsockname()[1]
            server.HOST, saved = "127.0.0.1", server.HOST
            try:
                return await server.main(port)
            finally:
                server.HOST = saved
    assert run(scenario()) == 1
    assert "already running" in capsys.readouterr().out


def test_open_flag_opens_the_two_pages_once_the_port_answers(monkeypatch):
    opened = []
    monkeypatch.setattr(server.webbrowser, "open", opened.append)
    monkeypatch.setattr(server, "log", lambda text: None)

    async def scenario():
        port = free_port()
        task = asyncio.create_task(server.main(port, open_pages=True))
        await asyncio.sleep(0.5)
        async with connect("ws://localhost:%d" % port):  # the port answers
            pass
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    run(scenario())
    assert [u.rsplit("/", 1)[1] for u in opened] == list(server.PAGES)
    assert all(u.startswith("file:///") for u in opened)


def test_the_real_script_survives_arabic_in_a_log_that_cannot_show_it():
    # The original printed emoji and crashed (UnicodeEncodeError) as soon as its output went to a file.
    port = free_port()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env["PYTHONIOENCODING"] = "cp1252"  # like a Windows log file
    proc = subprocess.Popen([sys.executable, str(HERE / "server_4ciphers.py"), "--port", str(port)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    try:
        async def scenario():
            for _ in range(50):  # wait until the port answers
                try:
                    async with connect("ws://localhost:%d" % port) as a, connect("ws://localhost:%d" % port) as b:
                        await a.send(msg("مرحبا 🙂"))
                        return (await next_frame(b, "message"))["ciphertext"]
                except OSError:
                    await asyncio.sleep(0.1)
        assert run(scenario()) == "مرحبا 🙂"
        assert proc.poll() is None  # still running
    finally:
        proc.terminate()
        output = proc.communicate(timeout=5)[0].decode("cp1252")
    assert "\\u0645" in output  # the Arabic letter was written as م instead of crashing the server
