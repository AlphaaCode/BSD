"""Caesar cipher logic: no GUI and no input(), so the CLI, the desktop app and the tests all import it.

The whole idea fits in one picture: write the alphabet, write it again moved `key` places to the left,
and replace every letter by the one under it.   key = 3:
    A B C D E F G ...        plain letters (what you type when encrypting)
    D E F G H I J ...        cipher letters (what comes out)
Decrypting is the same thing in the other direction.

caesar.js is the same logic for the web page; both are tested against tests/vectors.json
so the two versions can never disagree.
"""
import re
from string import ascii_uppercase

ALPHABET = ascii_uppercase  # "ABCDEFGHIJKLMNOPQRSTUVWXYZ": A = 0, B = 1 ... Z = 25

EMPTY_KEY_MSG = "Please enter a key (a whole number, for example 3)."
BAD_KEY_MSG = "The key must be a whole number, for example 3 or -5 (no decimals, no letters)."


def shifted_alphabet(shift):
    """The alphabet moved `shift` places to the left: shift 3 -> 'DEFGHIJKLMNOPQRSTUVWXYZABC'."""
    s = shift % 26  # Python's % is never negative, so a key of -3 behaves exactly like 23
    return ALPHABET[s:] + ALPHABET[:s]


def shift_text(text, shift):
    """Replace every letter A-Z / a-z by the letter `shift` places later; keep everything else as is.

    Only the 52 ASCII letters are touched. Digits, spaces, punctuation, accents (é, ß), Arabic, emoji
    stay unchanged and the case of each letter is kept. (The original GUI used str.isalpha(), which also
    matched é / ß / Arabic and turned them into random ASCII letters, so decryption could not restore them.)
    """
    shifted = shifted_alphabet(shift)
    table = str.maketrans(ALPHABET + ALPHABET.lower(), shifted + shifted.lower())
    return text.translate(table)


def encrypt(text, key):
    return shift_text(text, key)


def decrypt(text, key):
    return shift_text(text, -key)  # going back = shifting by the opposite key


def parse_key(text):
    """Turn what the user typed into a shift between 0 and 25, or raise ValueError with a friendly message.

    Any whole number is a valid key ('-3', '29', a 40-digit number...) because the alphabet only has 26
    letters: key k and key k + 26 give the same result. Anything else ('3.5', '1e1', 'abc') is refused
    instead of being silently misread.
    """
    s = text.strip()
    if not s:
        raise ValueError(EMPTY_KEY_MSG)
    # Explicit [0-9]: int() would also accept Arabic digits, '1_000' and so on.
    if not re.fullmatch(r"[+-]?[0-9]+", s):
        raise ValueError(BAD_KEY_MSG)
    # Reduce digit by digit so a huge key never overflows (and Python's 4300-digit int() limit never applies).
    r = 0
    for digit in s.lstrip("+-"):
        r = (r * 10 + int(digit)) % 26
    return -r % 26 if s[0] == "-" else r


def key_notice(text, shift):
    """Hint to show under the key field: ('warn' | 'info', message), or None.
    `text` is what the user typed, `shift` is parse_key(text)."""
    if shift == 0:
        return ("warn", "Shift 0 leaves the text unchanged, so nothing is hidden. "
                        "Pick a key that is not a multiple of 26.")
    typed = text.strip().lstrip("+")
    digits = typed.lstrip("-").lstrip("0")
    if ("-" if typed.startswith("-") else "") + digits != str(shift):
        return ("info", "Key %s is the same as shift %d: the alphabet has 26 letters, so keys repeat every 26."
                % (typed, shift))
    return None


def kept_note(text):
    """Explain why accented / non-Latin letters come out unchanged (None when there are none)."""
    if any(c.isalpha() and ord(c) > 127 for c in text):
        return "Accented and non-Latin letters (é, ñ, ع...) are not in the 26-letter alphabet, so they stay unchanged."
    return None


def first_letter_example(text, shift, decrypting=False):
    """The formula applied to the first letter of the text, e.g. 'H = 7 → (7 + 3) mod 26 = 10 → K'."""
    m = re.search(r"[A-Za-z]", text)
    if not m:
        return None
    s = shift % 26
    p = ord(m.group().upper()) - 65  # position in the alphabet: A = 0 ... Z = 25
    c = (p - s if decrypting else p + s) % 26  # the "mod 26" is what makes Z + 1 wrap around to A
    return "%s = %d → (%d %s %d) mod 26 = %d → %s" % (
        m.group().upper(), p, p, "-" if decrypting else "+", s, c, chr(c + 65))
