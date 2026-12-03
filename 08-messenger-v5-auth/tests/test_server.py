"""Server tests for TP08 (accounts): a real server on a free port, real WebSocket clients, and a TEMPORARY
users.json / chats.json in pytest's tmp_path: the tests never touch the real files or the real port 8766.
PBKDF2 runs with 1000 rounds here so that the tests stay fast (test_accounts.py checks the real setting).
"""
import asyncio
import hashlib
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

import accounts
import server_v5 as server

HERE = Path(__file__).resolve().parent.parent
PASSWORD = "Secret123"


@pytest.fixture(autouse=True)
def quick_hashes(monkeypatch):
    monkeypatch.setattr(accounts, "ITERATIONS", 1000)


class Relay:
    """`async with Relay(tmp_path) as r:` starts the TP08 handler on a free port with files in tmp_path,
    and records what the server logs."""

    def __init__(self, folder):
        self.users_file, self.chats_file = folder / "users.json", folder / "chats.json"

    async def __aenter__(self):
        self.log = []
        self._saved = (server.log, server.USERS_FILE, server.CHATS_FILE)
        server.log = self.log.append  # what the server prints = what the server sees
        server.USERS_FILE, server.CHATS_FILE = self.users_file, self.chats_file
        server.users = accounts.read_json(self.users_file, {})
        server.chats = accounts.read_json(self.chats_file, [])
        server.sessions.clear()
        server.online.clear()
        self.srv = await serve(server.handler, "127.0.0.1", 0, max_size=server.MAX_FRAME)
        self.url = "ws://127.0.0.1:%d" % self.srv.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *exc):
        self.srv.close()
        await self.srv.wait_closed()
        server.log, server.USERS_FILE, server.CHATS_FILE = self._saved

    def text(self):
        return "\n".join(self.log)

    def users_json(self):
        return self.users_file.read_text(encoding="utf-8")


async def next_frame(ws, *types, timeout=2):
    """Next frame of one of the given types (other frames in between are skipped)."""
    while True:
        frame = json.loads(await asyncio.wait_for(ws.recv(), timeout))
        if frame["type"] in types:
            return frame


async def nothing_of_type(ws, kind, wait=0.3):
    try:
        await next_frame(ws, kind, timeout=wait)
        return False
    except asyncio.TimeoutError:
        return True


async def ask(ws, frame, *types):
    """Send a frame (dict or raw text) and return the first answer of one of `types` (or an error)."""
    await ws.send(frame if isinstance(frame, (str, bytes)) else json.dumps(frame, ensure_ascii=False))
    return await next_frame(ws, *types, "error")


async def user(url, name, password=PASSWORD, register=True):
    """A connection logged in as `name` (the account is created first unless register=False)."""
    ws = await connect(url)
    if register:
        assert (await ask(ws, {"type": "register", "username": name, "password": password}, "registered"))["type"] == "registered"
    welcome = await ask(ws, {"type": "login", "username": name, "password": password}, "welcome")
    assert welcome["type"] == "welcome", welcome
    ws.token = welcome["token"]
    return ws


def msg(target, ciphertext, cipher="caesar", **extra):
    # ensure_ascii=False: send é or Arabic as real UTF-8, like the browser's JSON.stringify
    return json.dumps({"type": "message", "target": target, "cipher": cipher, "ciphertext": ciphertext, **extra},
                      ensure_ascii=False)


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 30))


# ---------- accounts ----------

def test_register_then_login_gives_a_token_a_profile_and_the_list_of_users(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await connect(r.url)
            assert await ask(ws, {"type": "register", "username": "  Alice ", "password": PASSWORD}, "registered") == \
                   {"type": "registered", "username": "Alice"}
            welcome = await ask(ws, {"type": "login", "username": "alice", "password": PASSWORD}, "welcome")
            assert (welcome["username"], len(welcome["token"]) >= 40) == ("Alice", True)
            assert welcome["profile"] == {"display_name": "Alice", "bio": "", "color": "#22d3ee"}
            assert (await next_frame(ws, "users"))["users"] == [{"username": "Alice", **welcome["profile"]}]
            await ws.close()
            stored = json.loads(r.users_json())["Alice"]["password"]
            assert stored["algorithm"] == "pbkdf2_sha256" and PASSWORD not in r.users_json()
    run(scenario())


def test_wrong_password_and_unknown_user_get_the_same_answer(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            (await user(r.url, "alice")).transport.abort()
            ws = await connect(r.url)
            wrong = await ask(ws, {"type": "login", "username": "alice", "password": "Secret124"}, "welcome")
            unknown = await ask(ws, {"type": "login", "username": "zed", "password": PASSWORD}, "welcome")
            no_password = await ask(ws, {"type": "login", "username": "alice"}, "welcome")
            assert wrong == unknown == no_password == {"type": "error", "about": "login", "message": server.WRONG_LOGIN}
            assert await ask(ws, msg("global", "X"), "message") == \
                   {"type": "error", "about": "message", "message": "Please log in first."}
            await ws.close()
        assert "! wrong password for alice" in r.text()
    run(scenario())


def test_a_username_is_taken_whatever_its_case_even_by_two_clients_at_the_same_time(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            (await user(r.url, "alice")).transport.abort()
            ws = await connect(r.url)
            again = await ask(ws, {"type": "register", "username": "ALICE", "password": PASSWORD}, "registered")
            assert again == {"type": "error", "about": "register", "message": 'The username "ALICE" is already taken.'}
            a, b = await connect(r.url), await connect(r.url)
            frame = {"type": "register", "username": "bob", "password": PASSWORD}
            answers = await asyncio.gather(ask(a, frame, "registered"), ask(b, frame, "registered"))
            assert sorted(x["type"] for x in answers) == ["error", "registered"]
            assert sorted(json.loads(r.users_json())) == ["alice", "bob"]
            for c in (ws, a, b):
                await c.close()
    run(scenario())


@pytest.mark.parametrize("name, password, why", [
    ("", PASSWORD, "3 to 20"), ("a b", PASSWORD, "no spaces"), ("<b>x</b>", PASSWORD, "no spaces"),
    (42, PASSWORD, "text"), ("x" * 5000, PASSWORD, "3 to 20"), ("carol", "short", "at least 8"), ("carol", None, "text"),
])
def test_bad_registrations_are_refused_with_a_reason(tmp_path, name, password, why):
    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await connect(r.url)
            answer = await ask(ws, {"type": "register", "username": name, "password": password}, "registered")
            await ws.close()
            return answer, r.users_json()
    answer, file = run(scenario())
    assert answer["about"] == "register" and why in answer["message"]
    assert json.loads(file) == {}


def test_passwords_are_never_logged_nor_stored(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await user(r.url, "alice")
            other = await connect(r.url)
            await ask(other, {"type": "login", "username": "alice", "password": "WrongGuess7"}, "welcome")
            await ws.close(); await other.close()
            return r.text(), r.users_json()
    log, file = run(scenario())
    for secret in (PASSWORD, "WrongGuess7"):
        assert secret not in log and secret not in file
    assert '"password": "***"' in log


def test_an_old_sha256_account_logs_in_and_its_hash_is_upgraded(tmp_path):
    salt = "4c1f00aa"
    old = {"moh ": {"password_hash": hashlib.sha256(("OldPass99" + salt).encode()).hexdigest(), "salt": salt,
                    "profile": {"display_name": "moh", "bio": "New to Messenger V5", "color": "#00d9ff"}}}
    (tmp_path / "users.json").write_text(json.dumps(old, indent=4), encoding="utf-8")  # as the original wrote it

    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await connect(r.url)
            assert (await ask(ws, {"type": "login", "username": "moh", "password": "nope"}, "welcome"))["type"] == "error"
            assert "password_hash" in r.users_json()  # a wrong password changes nothing
            welcome = await ask(ws, {"type": "login", "username": "moh", "password": "OldPass99"}, "welcome")
            assert welcome["username"] == "moh "
            entry = json.loads(r.users_json())["moh "]
            assert set(entry) == {"password", "profile"} and entry["password"]["algorithm"] == "pbkdf2_sha256"
            again = await ask(ws, {"type": "login", "username": "moh", "password": "OldPass99"}, "welcome")
            assert again["type"] == "welcome"
            await ws.close()
        assert "* password hash of moh  upgraded to PBKDF2" in r.text()
    run(scenario())


# ---------- sessions ----------

def test_the_token_works_after_a_refresh_and_logout_revokes_it(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            first = await user(r.url, "alice")
            first.transport.abort()  # the tab is refreshed: the connection is lost
            second = await connect(r.url)
            back = await ask(second, {"type": "resume", "token": first.token}, "welcome")
            assert (back["username"], back["token"]) == ("alice", first.token)
            assert await ask(second, {"type": "logout"}, "logged_out") == {"type": "logged_out"}
            third = await connect(r.url)
            refused = await ask(third, {"type": "resume", "token": first.token}, "welcome")
            assert refused["about"] == "resume" and "log in again" in refused["message"]
            for bad in (None, 42, "", "x" * 43):
                assert (await ask(third, {"type": "resume", "token": bad}, "welcome"))["type"] == "error"
            await second.close(); await third.close()
    run(scenario())


def test_two_tabs_of_the_same_user_both_stay_logged_in(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a1 = await user(r.url, "alice")
            a2 = await user(r.url, "alice", register=False)
            assert a1.token != a2.token
            a1.transport.abort(); a2.transport.abort()
            for token in (a1.token, a2.token):  # the original kept only the last token: refreshing tab 1 failed
                ws = await connect(r.url)
                assert (await ask(ws, {"type": "resume", "token": token}, "welcome"))["type"] == "welcome"
                await ws.close()
    run(scenario())


# ---------- messages ----------

def test_a_global_message_reaches_everyone_and_only_the_ciphertext_is_kept(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a, b, c = await user(r.url, "alice"), await user(r.url, "bob"), await user(r.url, "carol")
            await a.send(msg("global", "KHOOR", plaintext="HELLO", key="3", sender="bob", time="yesterday"))
            for ws in (a, b, c):
                got = await next_frame(ws, "message")
                assert set(got) == {"type", "sender", "target", "cipher", "ciphertext", "time"}
                assert (got["sender"], got["target"], got["ciphertext"]) == ("alice", "global", "KHOOR")
                await ws.close()
            stored = (tmp_path / "chats.json").read_text(encoding="utf-8")
            assert "KHOOR" in stored and "HELLO" not in stored and '"3"' not in stored
        assert "KHOOR" in r.text() and "> relayed to 3 connection(s)" in r.text()
    run(scenario())


def test_a_private_message_reaches_only_the_two_people(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a, b, c = await user(r.url, "alice"), await user(r.url, "bob"), await user(r.url, "carol")
            await a.send(msg("BOB", "SULYDWH", cipher="caesar"))  # the name is found whatever its case
            for ws in (a, b):
                got = await next_frame(ws, "message")
                assert (got["sender"], got["target"]) == ("alice", "bob")
            assert await nothing_of_type(c, "message")
            for ws in (a, b, c):
                await ws.close()
    run(scenario())


@pytest.mark.parametrize("frame, why", [
    (msg("global", "hello in clear", cipher="none"), "Unknown cipher"),
    (msg("nobody", "X"), "Unknown recipient"),
    (msg(None, "X"), "Unknown recipient"),
    (msg("global", "   "), "missing or empty"),
    (msg("global", {"x": 1}), "missing or empty"),
    (msg("global", "A" * 10_001), "too long"),
])
def test_bad_messages_are_refused_with_a_reason(tmp_path, frame, why):
    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await user(r.url, "alice")
            answer = await ask(ws, frame, "message")
            await ws.close()
            return answer, json.loads((tmp_path / "chats.json").read_text(encoding="utf-8"))
    answer, stored = run(scenario())
    assert answer["about"] == "message" and why in answer["message"]
    assert stored == []


def test_history_keeps_each_conversation_apart_and_survives_a_restart(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a, b, c = await user(r.url, "alice"), await user(r.url, "bob"), await user(r.url, "carol")
            for frame in (msg("global", "G1"), msg("bob", "AB1"), msg("carol", "AC1")):
                await a.send(frame)
                await next_frame(a, "message")
            await b.send(msg("alice", "BA1"))
            await next_frame(b, "message")
            for ws in (a, b, c):
                await ws.close()
        async with Relay(tmp_path) as r:  # the server restarted: chats.json is read again
            a = await user(r.url, "alice", register=False)
            seen = {}
            for target in ("global", "bob", "carol"):
                answer = await ask(a, {"type": "history", "target": target}, "history")
                seen[target] = [m["ciphertext"] for m in answer["messages"]]
            c = await user(r.url, "carol", register=False)
            seen["carol-bob"] = [m["ciphertext"] for m in (await ask(c, {"type": "history", "target": "bob"}, "history"))["messages"]]
            unknown = await ask(c, {"type": "history", "target": "nobody"}, "history")
            await a.close(); await c.close()
            return seen, unknown
    seen, unknown = run(scenario())
    assert seen == {"global": ["G1"], "bob": ["AB1", "BA1"], "carol": ["AC1"], "carol-bob": []}
    assert unknown["about"] == "history"


def test_a_profile_change_is_checked_and_shown_to_everyone(tmp_path):
    good = {"display_name": " Alice M. ", "bio": "TP08 ✓", "color": "#FF8800"}

    async def scenario():
        async with Relay(tmp_path) as r:
            a, b = await user(r.url, "alice"), await user(r.url, "bob")
            assert (await ask(a, {"type": "profile", "profile": good}, "profile"))["profile"] == \
                   {"display_name": "Alice M.", "bio": "TP08 ✓", "color": "#ff8800"}
            people = (await next_frame(b, "users"))["users"]
            while people[0]["display_name"] != "Alice M.":  # skip older lists still queued
                people = (await next_frame(b, "users"))["users"]
            refused = []
            for bad in ({**good, "password": "x"}, {**good, "display_name": "  "}, {**good, "color": "red;background:url(x)"},
                        {**good, "bio": "B" * 81}, {**good, "display_name": "tab\tname"}, "not a dict"):
                refused.append(await ask(a, {"type": "profile", "profile": bad}, "profile"))
            await a.close(); await b.close()
            return refused, json.loads(r.users_json())["alice"]["profile"]
    refused, stored = run(scenario())
    assert all(x["type"] == "error" and x["about"] == "profile" for x in refused)
    assert stored == {"display_name": "Alice M.", "bio": "TP08 ✓", "color": "#ff8800"}


@pytest.mark.parametrize("raw, about, why", [
    ("not json", "frame", "not valid JSON"), (b"\x00\x01", "frame", "Binary"), ('{"no": "type"}', "frame", '"type"'),
    ('["message"]', "frame", '"type"'), ('{"type": "dance"}', "dance", "Unknown frame type"),
])
def test_bad_frames_get_a_clear_error_and_the_connection_stays_usable(tmp_path, raw, about, why):
    async def scenario():
        async with Relay(tmp_path) as r:
            ws = await user(r.url, "alice")
            answer = await ask(ws, raw, "error")
            await ws.send(msg("global", "STILL OK"))
            still = (await next_frame(ws, "message"))["ciphertext"]
            await ws.close()
            return answer, still
    answer, still = run(scenario())
    assert (answer["about"], why in answer["message"], still) == (about, True, "STILL OK")


def test_a_huge_frame_closes_only_that_client(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a, b = await user(r.url, "alice"), await user(r.url, "bob")
            big = await connect(r.url, max_size=None)
            await big.send(json.dumps({"type": "login", "username": "x" * (server.MAX_FRAME + 10), "password": "p"}))
            with pytest.raises(ConnectionClosed):
                while True:
                    await asyncio.wait_for(big.recv(), 2)
            assert big.close_code == 1009
            await a.send(msg("global", "STILL WORKING"))
            assert (await next_frame(b, "message"))["ciphertext"] == "STILL WORKING"
            await a.close(); await b.close()
        assert any("1009 (message too big)" in line for line in r.log)
    run(scenario())


def test_a_client_vanishing_mid_send_does_not_break_the_others(tmp_path):
    async def scenario():
        async with Relay(tmp_path) as r:
            a, c = await user(r.url, "alice"), await user(r.url, "carol")
            b = await user(r.url, "bob")
            for i in range(50):
                await a.send(msg("global", "M%d" % i))
                if i == 10:
                    b.transport.abort()  # Bob disappears without a closing handshake
            assert [(await next_frame(c, "message"))["ciphertext"] for _ in range(50)] == ["M%d" % i for i in range(50)]
            people = (await next_frame(c, "users"))["users"]
            while len(people) != 2:
                people = (await next_frame(c, "users"))["users"]
            assert [p["username"] for p in people] == ["alice", "carol"]
            await a.close(); await c.close()
    run(scenario())


# ---------- start-up ----------

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "USERS_FILE", tmp_path / "users.json")
    monkeypatch.setattr(server, "CHATS_FILE", tmp_path / "chats.json")
    return tmp_path


def test_a_damaged_users_file_stops_the_server_and_is_not_overwritten(files, capsys):
    half = '{"alice": {"password_hash": "ab12", "salt": "cd'  # what a crash in the middle of a save leaves
    (files / "users.json").write_text(half, encoding="utf-8")
    assert run(server.main(free_port())) == 1
    assert "users.json is damaged" in capsys.readouterr().out
    assert (files / "users.json").read_text(encoding="utf-8") == half


def test_port_already_in_use_gives_a_friendly_message(files, capsys, monkeypatch):
    monkeypatch.setattr(server, "HOST", "127.0.0.1")
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        assert run(server.main(busy.getsockname()[1])) == 1
    assert "already running" in capsys.readouterr().out


def test_first_start_creates_empty_files_and_open_shows_two_pages(files, monkeypatch):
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
    assert [u.rsplit("/", 1)[1] for u in opened] == ["client_v5.html", "client_v5.html"]
    assert json.loads((files / "users.json").read_text()) == {}
    assert json.loads((files / "chats.json").read_text()) == []


def test_the_real_script_survives_arabic_in_a_log_that_cannot_show_it(tmp_path):
    folder = tmp_path / "tp08"  # a copy, so that the real script writes its users.json here
    folder.mkdir()
    for name in ("server_v5.py", "accounts.py"):
        (folder / name).write_bytes((HERE / name).read_bytes())
    port = free_port()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env["PYTHONIOENCODING"] = "cp1252"  # like a Windows log file
    proc = subprocess.Popen([sys.executable, str(folder / "server_v5.py"), "--port", str(port)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    try:
        async def scenario():
            for _ in range(50):  # wait until the port answers
                try:
                    ws = await connect("ws://localhost:%d" % port)
                    break
                except OSError:
                    await asyncio.sleep(0.1)
            await ask(ws, {"type": "register", "username": "مريم", "password": "كلمة سر طويلة"}, "registered")
            welcome = await ask(ws, {"type": "login", "username": "مريم", "password": "كلمة سر طويلة"}, "welcome")
            await ws.close()
            return welcome["username"]
        assert run(scenario()) == "مريم"
        assert proc.poll() is None
    finally:
        proc.terminate()
        output = proc.communicate(timeout=5)[0].decode("cp1252")
    assert "\\u0645" in output and "كلمة" not in output
    assert "مريم" in (folder / "users.json").read_text(encoding="utf-8")
