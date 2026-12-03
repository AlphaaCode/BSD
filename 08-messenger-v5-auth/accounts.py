"""TP08 - accounts: how passwords are stored and checked, and how users.json is written.

Kept apart from the server so that each rule can be tested alone (tests/test_accounts.py).

A password is never stored. For each account users.json keeps a random salt and
PBKDF2-HMAC-SHA256(password, salt) computed with ITERATIONS rounds:
  - the salt (random, different for each account) makes two equal passwords give two different hashes,
    so a table of precomputed hashes ("rainbow table") is useless;
  - the rounds make each try slow (about half a second): whoever steals users.json can test only a few
    passwords per second and per core, instead of hundreds of thousands with the old single SHA-256.
"""
import hashlib
import hmac
import json
import os
import secrets
import tempfile
import unicodedata
from pathlib import Path

ITERATIONS = 600_000  # OWASP 2023 value for PBKDF2-HMAC-SHA256 (the TP asks for at least 200 000)
SALT_BYTES = 16       # 128 random bits: two accounts never get the same salt
MIN_PASSWORD = 8      # length matters more than forced symbols (NIST SP 800-63B)
MAX_PASSWORD = 256    # long passphrases are welcome; a 1 MB "password" is only a way to slow the server
MIN_NAME = 3
MAX_NAME = 20
NAME_SYMBOLS = "_-."  # allowed in a username besides letters and digits


def hash_password(password, salt=None, iterations=None):
    """New users.json password entry: {"algorithm", "iterations", "salt", "hash"} (salt and hash in hex)."""
    if salt is None:
        salt = secrets.token_bytes(SALT_BYTES)  # secrets, not random: random is predictable
    iterations = iterations or ITERATIONS
    # "surrogatepass": a password with a broken character (possible in JSON) is hashed instead of crashing.
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "surrogatepass"), salt, iterations)
    return {"algorithm": "pbkdf2_sha256", "iterations": iterations, "salt": salt.hex(), "hash": digest.hex()}


def check_password(account, password):
    """True if `password` is the password of `account` (one users.json entry, new or old format)."""
    stored = account.get("password")
    if stored:  # current format
        candidate = hash_password(password, bytes.fromhex(stored["salt"]), stored["iterations"])["hash"]
        expected = stored["hash"]
    else:       # format of the original TP08: a single SHA-256 of password + salt
        candidate = hashlib.sha256((password + account["salt"]).encode("utf-8", "surrogatepass")).hexdigest()
        expected = account["password_hash"]
    # compare_digest takes the same time wherever the first different character is: "==" stops at the
    # first difference, and the time it takes would tell an attacker how many characters were right.
    return hmac.compare_digest(candidate, expected)


def needs_upgrade(account):
    """True for an old SHA-256 entry, or a PBKDF2 entry made with fewer rounds than today."""
    stored = account.get("password")
    return not stored or stored["iterations"] < ITERATIONS


def upgrade(account, entry):
    """Swap an old hash for `entry`, made by hash_password() at login: the only moment the password is known."""
    account.pop("password_hash", None)
    account.pop("salt", None)
    account["password"] = entry


def check_username(raw, existing):
    """Clean username for a NEW account, or ValueError with a message for the person."""
    if not isinstance(raw, str):
        raise ValueError("The username must be text.")
    # NFC: "é" can be typed as one character or as "e" + an accent; both become the same name.
    name = unicodedata.normalize("NFC", raw.strip())
    if not MIN_NAME <= len(name) <= MAX_NAME:
        raise ValueError(f"The username must have {MIN_NAME} to {MAX_NAME} characters.")
    if not all(c.isalnum() or c in NAME_SYMBOLS for c in name):
        raise ValueError("Use only letters, digits and _ - . in a username (no spaces).")
    if any(same_name(name, other) for other in existing):
        raise ValueError(f'The username "{name}" is already taken.')
    return name


def check_new_password(raw):
    """Password for a new account, or ValueError. It is never trimmed: spaces are part of a password."""
    if not isinstance(raw, str):
        raise ValueError("The password must be text.")
    if len(raw) < MIN_PASSWORD:
        raise ValueError(f"The password must have at least {MIN_PASSWORD} characters.")
    if len(raw) > MAX_PASSWORD:
        raise ValueError(f"The password is too long ({MAX_PASSWORD} characters at most).")
    return raw


def same_name(a, b):
    """"Alice", "alice" and " ALICE " are the same person: ignore case and spaces around."""
    return unicodedata.normalize("NFC", a.strip()).casefold() == unicodedata.normalize("NFC", b.strip()).casefold()


def find(users, name):
    """The username (key of `users`) matching `name`: exact spelling first, else see same_name().
    None if there is none, or if two OLD accounts differ only by case (the original allowed "Alice" and "alice")."""
    if name in users:
        return name
    matches = [key for key in users if same_name(key, name)]
    return matches[0] if len(matches) == 1 else None


def write_json_atomic(path, data):
    """Write the whole file or nothing: a crash in the middle never leaves a half-written users.json.

    1. write everything into a temporary file in the same folder, 2. force it onto the disk (fsync),
    3. os.replace() puts it in place of the old file in one single step (atomic on Windows and Linux).
    Until step 3 the old file is untouched; after it, the new file is complete.
    """
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)  # never leave the temporary file behind
        raise


def read_json(path, empty):
    """Load users.json or chats.json. Missing: create it with `empty` ({} or []).
    Damaged: ValueError, and the file is NOT overwritten (the original lost every account this way)."""
    path = Path(path)
    if not path.exists():
        write_json_atomic(path, empty)
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as err:
        raise ValueError(f"{path.name} is damaged ({err}).") from None
    if not isinstance(data, type(empty)):
        raise ValueError(f"{path.name} does not have the expected structure.")
    return data
