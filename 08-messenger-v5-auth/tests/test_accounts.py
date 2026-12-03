"""Tests of accounts.py: password hashing, upgrade of old accounts, usernames, safe writing of users.json."""
import hashlib
import hmac
import json
import os
import time

import pytest

import accounts


def legacy(password, salt="9f1c2b7a"):
    """An account as the ORIGINAL TP08 stored it: one SHA-256 of password + salt."""
    return {"password_hash": hashlib.sha256((password + salt).encode()).hexdigest(), "salt": salt, "profile": {}}


def fast():
    return accounts.hash_password("Secret123", iterations=1000)  # few rounds: keeps the tests quick


# ---------- hashing ----------

def test_the_real_settings_are_pbkdf2_sha256_with_a_16_byte_salt_and_at_least_200000_rounds():
    assert accounts.ITERATIONS >= 200_000
    entry = accounts.hash_password("correct horse")
    assert (entry["algorithm"], entry["iterations"], len(bytes.fromhex(entry["salt"]))) == \
           ("pbkdf2_sha256", accounts.ITERATIONS, 16)
    expected = hashlib.pbkdf2_hmac("sha256", b"correct horse", bytes.fromhex(entry["salt"]), accounts.ITERATIONS)
    assert entry["hash"] == expected.hex()


def test_each_guess_costs_an_attacker_real_time():
    start = time.perf_counter()
    accounts.hash_password("guess")
    assert time.perf_counter() - start > 0.05  # about 0.5 s here; one SHA-256 takes about 0.000002 s


def test_same_password_on_two_accounts_gives_two_different_hashes():
    a, b = fast(), fast()
    assert a["salt"] != b["salt"] and a["hash"] != b["hash"]


def test_the_entry_never_contains_the_password():
    assert "Secret123" not in json.dumps(fast())


def test_check_password_accepts_only_the_exact_password():
    account = {"password": fast()}
    assert accounts.check_password(account, "Secret123")
    for wrong in ["secret123", "Secret1234", "Secret12", " Secret123", ""]:
        assert not accounts.check_password(account, wrong), wrong


def test_the_comparison_is_constant_time(monkeypatch):
    calls = []
    real = hmac.compare_digest
    monkeypatch.setattr(accounts.hmac, "compare_digest", lambda a, b: calls.append((a, b)) or real(a, b))
    accounts.check_password({"password": fast()}, "WrongPass")
    accounts.check_password(legacy("OldPass99"), "OldPass99")
    assert len(calls) == 2  # both formats go through compare_digest, never ==


def test_a_broken_character_in_a_password_does_not_crash():
    account = {"password": accounts.hash_password("\ud800abcdefgh", iterations=1000)}
    assert accounts.check_password(account, "\ud800abcdefgh")
    assert not accounts.check_password(account, "abcdefgh")


# ---------- old accounts ----------

def test_an_old_sha256_account_still_logs_in_and_is_then_upgraded(monkeypatch):
    monkeypatch.setattr(accounts, "ITERATIONS", 1000)
    account = legacy("OldPass99")
    assert accounts.check_password(account, "OldPass99")
    assert not accounts.check_password(account, "OldPass98")
    assert accounts.needs_upgrade(account)
    accounts.upgrade(account, accounts.hash_password("OldPass99"))
    assert set(account) == {"password", "profile"}  # the old hash and salt are gone
    assert accounts.check_password(account, "OldPass99")
    assert not accounts.needs_upgrade(account)


def test_an_entry_with_fewer_rounds_than_today_also_needs_an_upgrade(monkeypatch):
    old = {"password": accounts.hash_password("Secret123", iterations=1000)}
    assert accounts.needs_upgrade(old)
    monkeypatch.setattr(accounts, "ITERATIONS", 1000)
    assert not accounts.needs_upgrade(old)


# ---------- usernames and passwords ----------

@pytest.mark.parametrize("raw, clean", [
    ("alice", "alice"), ("  Bob  ", "Bob"), ("jean-luc.p_2", "jean-luc.p_2"), ("مريم", "مريم"),
    ("élodie", "élodie"),  # "e" + combining accent becomes the single character "é"
])
def test_good_usernames(raw, clean):
    assert accounts.check_username(raw, {}) == clean


@pytest.mark.parametrize("raw, why", [
    ("", "3 to 20"), ("ab", "3 to 20"), ("x" * 21, "3 to 20"),
    ("a b", "no spaces"), ("<b>bold</b>", "no spaces"), ("tab\there", "no spaces"), ("zero​width", "no spaces"),
    (42, "text"), (None, "text"),
    ("ALICE", "already taken"), (" alice ", "already taken"),
])
def test_bad_usernames(raw, why):
    with pytest.raises(ValueError, match=why):
        accounts.check_username(raw, {"alice": {}})


def test_password_rules():
    assert accounts.check_new_password("  spaces count ") == "  spaces count "  # never trimmed
    for bad, why in [("short", "at least 8"), ("", "at least 8"), ("x" * 257, "too long"), (12345678, "text")]:
        with pytest.raises(ValueError, match=why):
            accounts.check_new_password(bad)


def test_find_tries_the_exact_name_then_ignores_case_and_spaces():
    users = {"Alice": {}, "moh ": {}, "bob": {}, "Bob": {}}
    assert accounts.find(users, "Alice") == "Alice"
    assert accounts.find(users, "alice") == "Alice"
    assert accounts.find(users, "moh") == "moh "  # old account created with a space at the end
    assert (accounts.find(users, "bob"), accounts.find(users, "Bob")) == ("bob", "Bob")
    assert accounts.find(users, "BOB") is None  # two old accounts that differ only by case: ambiguous
    assert accounts.find(users, "zed") is None


# ---------- files ----------

def test_write_json_atomic_writes_everything_and_leaves_no_temporary_file(tmp_path):
    f = tmp_path / "users.json"
    accounts.write_json_atomic(f, {"مريم": {"bio": "été"}})
    assert json.loads(f.read_text(encoding="utf-8")) == {"مريم": {"bio": "été"}}
    assert os.listdir(tmp_path) == ["users.json"]


def test_a_crash_while_writing_leaves_the_old_file_intact(tmp_path, monkeypatch):
    f = tmp_path / "users.json"
    accounts.write_json_atomic(f, {"alice": "old"})

    def disk_full(data, fp, **kwargs):
        fp.write('{"alice": "ne')  # half of the new content is written...
        raise OSError("No space left on device")  # ...then the write fails
    monkeypatch.setattr(accounts.json, "dump", disk_full)
    with pytest.raises(OSError):
        accounts.write_json_atomic(f, {"alice": "new", "bob": "new"})
    assert json.loads(f.read_text(encoding="utf-8")) == {"alice": "old"}
    assert os.listdir(tmp_path) == ["users.json"]


def test_if_the_final_swap_fails_the_old_file_is_kept(tmp_path, monkeypatch):
    f = tmp_path / "users.json"
    accounts.write_json_atomic(f, {"alice": "old"})

    def locked(src, dst):
        raise PermissionError("file in use")
    monkeypatch.setattr(accounts.os, "replace", locked)
    with pytest.raises(PermissionError):
        accounts.write_json_atomic(f, {"alice": "new"})
    assert json.loads(f.read_text(encoding="utf-8")) == {"alice": "old"}
    assert os.listdir(tmp_path) == ["users.json"]


def test_read_json_creates_a_missing_file_empty(tmp_path):
    assert accounts.read_json(tmp_path / "users.json", {}) == {}
    assert json.loads((tmp_path / "users.json").read_text(encoding="utf-8")) == {}
    assert accounts.read_json(tmp_path / "chats.json", []) == []


def test_a_damaged_file_is_refused_and_never_overwritten(tmp_path):
    f = tmp_path / "users.json"
    half = '{"alice": {"password_hash": "ab'
    f.write_text(half, encoding="utf-8")
    with pytest.raises(ValueError, match="damaged"):
        accounts.read_json(f, {})
    assert f.read_text(encoding="utf-8") == half
    f.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="structure"):
        accounts.read_json(f, {})
