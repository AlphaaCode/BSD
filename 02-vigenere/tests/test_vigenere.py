import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import vigenere as v  # noqa: E402

CH = HERE / "challenges"


def test_subject_examples():
    assert v.encrypt("ATTAQUE A L'AUBE", "CLE") == "CEXCBYG L P'CFFG"
    assert v.encrypt("LA CLE, 14H", "TP") == "EP VAX, 14W"


def test_normalize_accents():
    assert v.normalize("Clé à l'école") == "CLE A L'ECOLE"
    assert v.encrypt("é", "B") == "F"


def test_key_skips_non_letters_and_roundtrip():
    text = "Rendez-vous à 14h, près de l'église !"
    c = v.encrypt(text, "Sécurité")
    assert v.decrypt(c, "SECURITE") == v.normalize(text)


def test_empty_key_rejected():
    import pytest
    with pytest.raises(ValueError):
        v.encrypt("ABC", "123")


def test_breaker_generic_text():
    plain = (CH / "flag_casseur.txt").read_text(encoding="utf-8")
    plain = v.decrypt(plain, "DYWZZUBEHU")            # a real French text
    for key in ["CLE", "SECRET", "BIOINFO", "USTHBALGER"]:
        assert v.break_key(v.encrypt(plain, key), len(key)) == key
        assert v.best_length(v.encrypt(plain, key))["key"] == key


def test_challenges():
    assert v.decrypt("TOZPLBYB", "MVUCFSX") == "HTFNGJBP"
    t = (CH / "flag_casseur.txt").read_text(encoding="utf-8")
    assert v.break_key(t, 10) == "DYWZZUBEHU"
    assert v.decrypt(t, "DYWZZUBEHU").startswith("LE MATIN, LE MARCHE")
    b = (CH / "bonus.txt").read_text(encoding="utf-8")
    best = v.best_length(b)
    assert (best["L"], best["key"]) == (8, "XAUTISRA")
