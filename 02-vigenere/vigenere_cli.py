"""TP2 - CryptoBox Vigenère, terminal version (same algorithms as the web page)."""
import sys
from pathlib import Path

import vigenere as v


def read_text(prompt: str) -> str:
    """Read a text: either a path to a .txt file, or the text typed directly.
    Long ciphertexts are easier to give as a file (see challenges/)."""
    raw = input(prompt).strip().strip('"')
    if raw.lower().endswith(".txt") and Path(raw).is_file():
        return Path(raw).read_text(encoding="utf-8")
    return raw


def main() -> None:
    print("=" * 56)
    print("      CRYPTOBOX - TP2 VIGENERE (USTHB, BSD)")
    print("=" * 56)
    while True:
        print("\n1. Chiffrer            2. Déchiffrer")
        print("3. Casser (L connue)   4. Casser (L inconnue, L = 2..10)")
        print("5. Vérifier les exemples du sujet")
        print("0. Quitter")
        choice = input("\nVotre choix : ").strip()
        try:
            if choice in ("1", "2"):
                text = read_text("Texte (ou chemin d'un .txt) : ")
                key = input("Clé : ")
                f = v.encrypt if choice == "1" else v.decrypt
                print("\nRésultat :", f(text, key))
            elif choice == "3":
                text = read_text("Texte chiffré (ou chemin d'un .txt) : ")
                L = int(input("Longueur de la clé L : "))
                key = v.break_key(text, L)
                print(f"\nClé trouvée : {key}   ->  BSD{{{key}}}")
                print("\nTexte déchiffré :\n" + v.decrypt(text, key))
            elif choice == "4":
                text = read_text("Texte chiffré (ou chemin d'un .txt) : ")
                print(f"\n{'L':>3}  {'clé':<12} {'IC moyen':>9}")
                for r in v.guess_length(text):
                    print(f"{r['L']:>3}  {r['key']:<12} {r['ic']:>9.4f}")
                best = v.best_length(text)
                print(f"\nPlus petite longueur lisible : L = {best['L']}, clé = {best['key']}  ->  BSD{{{best['key']}}}")
                print("\nTexte déchiffré :\n" + v.decrypt(text, best["key"]))
            elif choice == "5":
                for plain, key, want in [("ATTAQUE A L'AUBE", "CLE", "CEXCBYG L P'CFFG"),
                                         ("LA CLE, 14H", "TP", "EP VAX, 14W")]:
                    got = v.encrypt(plain, key)
                    print(f"{key:>4} : {plain} -> {got}   {'OK' if got == want else 'ERREUR'}")
            elif choice == "0":
                print("Au revoir !")
                return
            else:
                print("Choix invalide.")
        except ValueError as e:
            print("Erreur :", e)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
