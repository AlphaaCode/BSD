"""Tests for TP01 (Caesar cipher). Run with:  pytest   (or run_tests.bat / run_tests.sh)

The cipher cases live in tests/vectors.json and are shared with the JavaScript tests,
so caesar.py and caesar.js are checked against exactly the same expected values.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import caesar

TP_DIR = Path(__file__).resolve().parent.parent
V = json.loads((Path(__file__).with_name("vectors.json")).read_text(encoding="utf-8"))
PANGRAM = "The quick brown fox jumps over the lazy dog"


# ---------- known vectors (textbook values, written by hand) ----------

def test_hello_plus_3_is_khoor():
    assert caesar.encrypt("HELLO", 3) == "KHOOR"
    assert caesar.decrypt("KHOOR", 3) == "HELLO"


def test_wikipedia_pangram():
    assert caesar.encrypt("THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG", 3) == \
        "WKH TXLFN EURZQ IRA MXPSV RYHU WKH ODCB GRJ"


def test_alphabet_wraps_around():
    assert caesar.encrypt("XYZ", 3) == "ABC"
    assert caesar.decrypt("ABC", 3) == "XYZ"


# ---------- shared vectors: edge cases (case, punctuation, accents, key 0/26/negative/huge...) ----------

@pytest.mark.parametrize("case", V["shift"], ids=lambda c: f"{c['text'][:14]!r}+{c['key']}")
def test_encrypt_matches_vector_and_round_trips(case):
    assert caesar.encrypt(case["text"], case["key"]) == case["result"]
    assert caesar.decrypt(case["result"], case["key"]) == case["text"]


@pytest.mark.parametrize("case", V["alphabet"], ids=lambda c: f"key{c['key']}")
def test_shifted_alphabet(case):
    assert caesar.shifted_alphabet(case["key"]) == case["alphabet"]


# ---------- properties ----------

def test_round_trip_for_every_key_and_tricky_text():
    text = PANGRAM + " ÉCOLE été straße مرحبا 🔒 123 !?\n\t"
    for key in range(-60, 61):
        assert caesar.decrypt(caesar.encrypt(text, key), key) == text


def test_keys_repeat_every_26():
    for key in range(-30, 30):
        assert caesar.encrypt(PANGRAM, key) == caesar.encrypt(PANGRAM, key + 26)


def test_key_0_and_26_change_nothing():
    assert caesar.encrypt(PANGRAM, 0) == caesar.encrypt(PANGRAM, 26) == PANGRAM


def test_negative_key_is_the_reverse_shift():
    assert caesar.encrypt("HELLO", -3) == caesar.decrypt("HELLO", 3)


def test_rot13_applied_twice_is_identity():
    assert caesar.encrypt(caesar.encrypt(PANGRAM, 13), 13) == PANGRAM


def test_case_is_kept_and_non_letters_are_untouched():
    out = caesar.encrypt("Ab, 12! é\n", 1)
    assert out == "Bc, 12! é\n"


def test_length_never_changes():  # the original CLI turned 'ß' into 'SS' with str.upper()
    for text in ["straße", "ﬁsh", "İstanbul"]:
        assert len(caesar.encrypt(text, 5)) == len(text)


def test_weakness_only_25_keys_so_brute_force_finds_the_plaintext():
    # Why Caesar is weak: an attacker simply tries every key and reads the result.
    candidates = [caesar.decrypt("KHOOR", k) for k in range(26)]
    assert len(set(candidates)) == 26
    assert candidates[3] == "HELLO"


# ---------- parse_key ----------

@pytest.mark.parametrize("case", V["parse_key_ok"], ids=lambda c: repr(c["input"][:12]))
def test_parse_key_accepts_any_whole_number(case):
    assert caesar.parse_key(case["input"]) == case["shift"]


@pytest.mark.parametrize("case", V["parse_key_error"], ids=lambda c: repr(c["input"]))
def test_parse_key_refuses_everything_else_with_a_friendly_message(case):
    with pytest.raises(ValueError) as err:
        caesar.parse_key(case["input"])
    assert str(err.value) == case["message"]


def test_parse_key_handles_a_10000_digit_key():  # Python's int() would refuse this (4300-digit limit)
    expected = sum(7 * pow(10, i, 26) for i in range(10000)) % 26  # 7777...7 = sum of 7 * 10^i
    assert caesar.parse_key("7" * 10000) == expected


# ---------- hints shown in the UIs ----------

@pytest.mark.parametrize("case", V["key_notice"], ids=lambda c: repr(c["key"]))
def test_key_notice(case):
    got = caesar.key_notice(case["key"], case["shift"])
    expected = case["notice"] and (case["notice"]["level"], case["notice"]["message"])
    assert got == expected


@pytest.mark.parametrize("case", V["kept_note"], ids=lambda c: repr(c["text"]))
def test_kept_note(case):
    assert caesar.kept_note(case["text"]) == case["note"]


@pytest.mark.parametrize("case", V["first_letter_example"], ids=lambda c: repr(c["text"]))
def test_first_letter_example(case):
    assert caesar.first_letter_example(case["text"], case["key"], case["decrypting"]) == case["example"]


# ---------- command line, end to end (the real script, fed through stdin) ----------

def run_cli(*lines):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, str(TP_DIR / "caesar_cli.py")], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=20)
    return p


def test_cli_encrypts():
    p = run_cli("Hello, World!", "3", "e", "exit")
    assert "Encrypted message: Khoor, Zruog!" in p.stdout and p.returncode == 0


def test_cli_decrypts_and_enter_means_encrypt():
    assert "Decrypted message: HELLO" in run_cli("KHOOR", "3", "d", "exit").stdout
    assert "Encrypted message: KHOOR" in run_cli("HELLO", "3", "", "exit").stdout


def test_cli_accepts_negative_and_huge_keys_and_explains_them():
    out = run_cli("HELLO", "-3", "e", "HELLO", "1" + "0" * 30, "e", "exit").stdout
    assert "Encrypted message: EBIIL" in out
    assert "Encrypted message: VSZZC" in out  # 10**30 mod 26 = 14
    assert "is the same as shift 23" in out


def test_cli_bad_key_asks_again_instead_of_crashing():
    p = run_cli("HELLO", "abc", "²", "3.5", "3", "e", "exit")
    assert p.stdout.count("The key must be a whole number") == 3
    assert "Encrypted message: KHOOR" in p.stdout and p.stderr == "" and p.returncode == 0


def test_cli_empty_message_is_refused_politely():
    out = run_cli("", "   ", "HELLO", "3", "e", "exit").stdout
    assert out.count("The message is empty") == 2 and "Encrypted message: KHOOR" in out


def test_cli_keeps_case_and_accents():
    assert "Encrypted message: Fdié" in run_cli("Café", "3", "e", "exit").stdout


def test_cli_survives_ctrl_d_and_ctrl_c_without_a_traceback():
    p = run_cli("HELLO", "3")  # input ends without 'exit' -> EOFError in the original
    assert p.returncode == 0 and "Traceback" not in p.stderr


# ---------- alphabet matrix and GUI ----------

def test_alphabet_matrix_is_a0_to_z25_in_two_rows_of_13():
    import alphabet_matrix
    rows = alphabet_matrix.generate_alphabet_matrix()
    assert [len(r) for r in rows] == [13, 13]
    flat = [pair for row in rows for pair in row]
    assert flat == [(chr(65 + i), i) for i in range(26)]


def test_alphabet_matrix_script_prints_the_table():
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    out = subprocess.run([sys.executable, str(TP_DIR / "alphabet_matrix.py")], capture_output=True, text=True,
                         env=env, timeout=20).stdout.splitlines()
    assert out[0].startswith("A= 0  B= 1") and out[0].endswith("M=12")
    assert out[1].startswith("N=13") and out[1].endswith("Z=25")


def test_gui_file_has_no_syntax_error():
    # The window itself needs a display (Tk), so only check that the file compiles; the cipher it calls is tested above.
    source = (TP_DIR / "caesar_gui.py").read_text(encoding="utf-8")
    compile(source, "caesar_gui.py", "exec")
