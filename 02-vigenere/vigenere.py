"""TP2 - Vigenère: encryption/decryption (Part A) and automatic breaker (Part B).

Written by hand, no crypto library. Conventions from the TP subject:
  * everything is uppercased and accents are removed ("Clé à l'école" -> "CLE A L'ECOLE")
  * spaces, digits and punctuation are copied unchanged
  * the key only advances on letters
"""
import unicodedata
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def normalize(text: str) -> str:
    """Uppercase + remove accents. NFD splits 'É' into 'E' + combining accent;
    we drop the combining marks. Œ/Æ ligatures are expanded."""
    text = text.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE")
    decomposed = unicodedata.normalize("NFD", text)
    no_accents = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return no_accents.upper()


def _clean_key(key: str) -> list[int]:
    """Key -> list of shifts (A=0 ... Z=25). Only letters are kept."""
    shifts = [ALPHABET.index(c) for c in normalize(key) if c in ALPHABET]
    if not shifts:
        raise ValueError("La clé doit contenir au moins une lettre.")
    return shifts


def _vigenere(text: str, key: str, direction: int) -> str:
    """direction = +1 to encrypt, -1 to decrypt."""
    shifts = _clean_key(key)
    out = []
    k = 0  # position in the key, advances ONLY on letters
    for c in normalize(text):
        if c in ALPHABET:
            p = ALPHABET.index(c)
            out.append(ALPHABET[(p + direction * shifts[k % len(shifts)]) % 26])
            k += 1
        else:
            out.append(c)  # space, digit, punctuation: copied as is
    return "".join(out)


def encrypt(plaintext: str, key: str) -> str:
    return _vigenere(plaintext, key, +1)


def decrypt(ciphertext: str, key: str) -> str:
    return _vigenere(ciphertext, key, -1)


# ---------------- Part B: breaker ----------------

def letters_only(text: str) -> str:
    return "".join(c for c in normalize(text) if c in ALPHABET)


def columns(text: str, L: int) -> list[str]:
    """Column i = letters i, i+L, i+2L ... (0-based)."""
    s = letters_only(text)
    return [s[i::L] for i in range(L)]


def break_key(ciphertext: str, L: int) -> str:
    """Method of the subject: in each column the most frequent letter is an encrypted E.
    shift = that letter - E (mod 26); key letter = letter of rank shift."""
    if L < 1:
        raise ValueError("L doit être >= 1")
    key = []
    for col in columns(ciphertext, L):
        if not col:
            key.append("A")
            continue
        most_common = Counter(col).most_common(1)[0][0]
        shift = (ALPHABET.index(most_common) - ALPHABET.index("E")) % 26
        key.append(ALPHABET[shift])
    return "".join(key)


# French letter frequencies (%), used only to score how "readable" a decryption is.
FRENCH_FREQ = {
    "E": 14.7, "A": 7.6, "S": 7.9, "I": 7.5, "T": 7.2, "N": 7.1, "R": 6.6, "U": 6.3,
    "L": 5.5, "O": 5.4, "D": 3.7, "C": 3.3, "M": 3.0, "P": 3.0, "V": 1.6, "Q": 1.4,
    "F": 1.1, "B": 0.9, "G": 0.9, "H": 0.7, "J": 0.6, "X": 0.4, "Y": 0.3, "Z": 0.1,
    "W": 0.05, "K": 0.05,
}


def french_score(text: str) -> float:
    """Chi-squared distance to French frequencies (lower = more French-looking)."""
    s = letters_only(text)
    n = len(s) or 1
    counts = Counter(s)
    return sum((counts.get(c, 0) - n * f / 100) ** 2 / (n * f / 100) for c, f in FRENCH_FREQ.items())


def index_of_coincidence(s: str) -> float:
    n = len(s)
    if n < 2:
        return 0.0
    return sum(v * (v - 1) for v in Counter(s).values()) / (n * (n - 1))


def guess_length(ciphertext: str, min_l: int = 2, max_l: int = 10) -> list[dict]:
    """Bonus: try L = min_l..max_l. For each L: key found, average index of coincidence of the
    columns (~0.078 for French, ~0.038 for random) and French score of the decryption.
    The right L is the SMALLEST one that gives a readable text."""
    results = []
    for L in range(min_l, max_l + 1):
        key = break_key(ciphertext, L)
        ic = sum(index_of_coincidence(c) for c in columns(ciphertext, L)) / L
        results.append({"L": L, "key": key, "ic": ic, "score": french_score(decrypt(ciphertext, key))})
    return results


def best_length(ciphertext: str, min_l: int = 2, max_l: int = 10) -> dict:
    """Smallest L whose columns look like French. Multiples of the true length also look French,
    so we keep the SMALLEST L whose IC is close (>= 85 %) to the best IC found."""
    results = guess_length(ciphertext, min_l, max_l)
    top = max(r["ic"] for r in results)
    return next(r for r in results if r["ic"] >= 0.85 * top)
