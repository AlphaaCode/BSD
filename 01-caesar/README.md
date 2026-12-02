# TP01 — Chiffre de César

**Objectif :** programmer le plus vieux chiffrement par substitution (le chiffre de César)
et comprendre pourquoi il est très faible.

| Fenêtre (desktop) | Page web | Terminal |
|---|---|---|
| `caesar_gui.py` | `caesar_web.html` (double-clic, sans installation) | `caesar_cli.py` |

## 1. Le principe (expliqué simplement)

On numérote les lettres : **A = 0, B = 1, … Z = 25** (c'est la table affichée par `alphabet_matrix.py`).
Le chiffrement décale chaque lettre de *k* places (la **clé**), et on revient au début après Z :

```
chiffrer    :  C = (P + k) mod 26        P = lettre claire, C = lettre chiffrée
déchiffrer  :  P = (C − k) mod 26
```

Exemple avec k = 3 : `H` (7) → (7 + 3) mod 26 = 10 → `K`. Et `X` (23) → (23 + 3) mod 26 = 0 → `A`
(c'est le « mod 26 » qui fait le tour de l'alphabet). `HELLO` devient `KHOOR`.

Autre façon de voir la même chose : on écrit l'alphabet, puis on l'écrit une seconde fois décalé de *k* places ;
chiffrer = remplacer chaque lettre par celle qui est en dessous. C'est exactement ce que montre la bande
« How the key moves the alphabet » dans les deux applications, et c'est ce que fait `caesar.py`
(`shifted_alphabet` + `str.translate`).

C'est un chiffrement **symétrique** : la même clé sert à chiffrer et à déchiffrer.

### Règles choisies (identiques dans le terminal, la fenêtre et la page web)

- Seules les 52 lettres **A–Z / a–z** sont décalées, la casse est conservée.
- Chiffres, espaces, ponctuation, retours à la ligne, **accents (é, ç…), arabe, emoji** ne changent pas :
  ils ne font pas partie de l'alphabet de 26 lettres (les applications le signalent).
- **Toute clé entière est acceptée** (`3`, `-5`, `29`, `0`, un nombre à 40 chiffres…) car la clé *k* et la clé
  *k + 26* donnent le même résultat : `29` revient à `3`, `-3` revient à `23`.
  Les clés `0` et `26` (et leurs multiples) ne cachent rien : l'application avertit.
  Ce qui n'est pas un entier (`3.5`, `1e1`, `abc`, vide) est refusé avec un message clair.

## 2. Pourquoi c'est faible, et comment le casser

1. **Force brute.** Il n'y a que **25 clés utiles** (la 26ᵉ ne change rien). Un attaquant essaie les 25 clés
   et lit celle qui donne du texte lisible. Exemple avec le message intercepté `KHOOR` :

   ```
   clé  1 -> JGNNQ     clé  2 -> IFMMP     clé  3 -> HELLO  <- lisible, c'est gagné
   clé  4 -> GDKKN     clé  5 -> FCJJM     … (jusqu'à la clé 25)
   ```

   Le test `test_weakness_only_25_keys_so_brute_force_finds_the_plaintext` le démontre avec le code du TP.
2. **Analyse de fréquences.** Le chiffre de César ne mélange pas les lettres, il les renomme : la lettre la plus
   fréquente d'un long texte chiffré correspond (en français comme en anglais) à `E`. Si c'est `H`, alors
   E → H, donc la clé est 3. Un seul calcul suffit, sans même essayer les 25 clés.
3. **Remède (TP02) :** Vigenère utilise une clé de plusieurs lettres, donc plusieurs décalages différents,
   ce qui brouille les fréquences.

## 3. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 fenêtre, 2 page web, 3 terminal, 4 matrice, 5 tests) | double-clic sur `run.bat` | `./run.sh` |

Le lanceur crée un environnement `.venv` et installe `customtkinter` tout seul (Python 3.9+ requis ; sous Linux la
fenêtre demande Tk : `sudo apt install python3-tk`). On peut aussi ouvrir `caesar_web.html` directement : aucun
serveur, aucune connexion Internet nécessaires.

## 4. Tester

Double-clic sur `run_tests.bat` (ou `./run_tests.sh`) : lance **pytest** (Python) puis **node --test**
(JavaScript, Node 18+ ; si Node est absent le script le dit clairement au lieu de l'ignorer en silence).

- La logique est séparée de l'interface : `caesar.py` (Python) et `caesar.js` (page web) contiennent la même
  logique, sans fenêtre ni `input()`, donc testable.
- `tests/vectors.json` contient les cas de test **partagés** : les deux versions sont vérifiées avec exactement
  les mêmes valeurs attendues, elles ne peuvent donc pas se contredire (c'était le cas dans la version d'origine).
  Vecteurs classiques : `HELLO` + 3 = `KHOOR`, le pangramme de Wikipédia, ROT13 appliqué deux fois…
- Cas limites : minuscules, espaces/ponctuation/accents/chiffres, clé 0 / 26 / négative / énorme, texte vide,
  clé vide ou invalide, aller-retour chiffrer → déchiffrer pour toutes les clés de −60 à 60,
  terminal de bout en bout (via l'entrée standard), matrice de l'alphabet.
- Résultat : **113 tests Python et 102 tests JavaScript réussis.**
  La fenêtre Tk n'est pas testée automatiquement (elle a besoin d'un écran) : le test vérifie seulement que son
  fichier compile ; je l'ai pilotée à la main (saisie, clés invalides, copie) et sa logique est celle de `caesar.py`.
  Je me suis aussi assuré que les tests *échouent* quand on casse volontairement le code (5 sabotages détectés).

## 5. Ce que j'ai corrigé et amélioré par rapport à la version d'origine

L'historique git garde la version d'origine : `git diff <commit "TP01: original version"> tp01 -- 01-caesar`.

| Où | Problème trouvé | Correction |
|---|---|---|
| Fenêtre | `str.isalpha()` accepte aussi é, ß, ñ, l'arabe… : ils étaient transformés en lettres ASCII au hasard et le déchiffrement ne les retrouvait pas (`été` → `jwj` → `gtg`) | seules les lettres A–Z/a–z sont décalées, le reste est laissé tel quel |
| Terminal | tout passé en majuscules (`.upper()`), et `ß` devenait `SS` (le texte change de longueur) | casse conservée, longueur identique |
| Terminal | `isdigit()` refusait les clés négatives ; la clé `²` faisait planter le programme (`ValueError`) ; Ctrl+D affichait une erreur Python | `parse_key` accepte tout entier et refuse le reste avec un message ; sortie propre |
| Terminal | pas de déchiffrement ; le script s'exécutait à l'import (donc intestable) | choix chiffrer/déchiffrer ; fonctions importables |
| Fenêtre + web | clés 0, 26, négatives ou > 25 refusées (« entre 1 et 25 », alors que ce sont des clés valides) | toute clé entière acceptée, ramenée modulo 26 avec une note (« la clé 29 revient au décalage 3 ») |
| Web | la touche Entrée était bloquée dans la zone de texte, et Entrée sur le bouton *Decrypt* lançait *Encrypt* | résultat affiché en direct, plus de gestion de touches ; le clavier fonctionne normalement |
| Web | `parseInt` : `1e1` lu comme 1, `3.7` lu comme 3, sans prévenir | lecture stricte de la clé |
| Web | un message d'erreur disparaissait trop tôt (le minuteur de l'erreur précédente n'était pas annulé) ; faux délai de 500 ms | plus de minuteur ni de faux délai |
| Web | icône `/cyber-security.png` introuvable en double-clic (erreur 404) ; polices Google = requêtes externes | icône intégrée, polices du système : fonctionne hors ligne |
| Web | décryptage avec un décalage > 26 donnait des caractères aberrants (latent) | modulo correct pour tout entier |
| Fenêtre + web | `strip()` / `trim()` supprimaient les espaces au début et à la fin du message | message conservé tel quel |
| Lanceurs | `run.bat` / `run.sh` dépendaient du dossier `../../scripts` : ils ne marchaient plus si on téléchargeait le TP seul ; `run.sh` avait des fins de ligne Windows | lanceurs autonomes ; `.gitattributes` force les bons fins de ligne |
| Interface | pas de copie, pas de visualisation de la clé | bouton **Copy**, bascule Encrypt/Decrypt, bande de l'alphabet décalé, formule appliquée à la première lettre, messages d'aide, même palette (`style.css`) dans la page et la fenêtre |

Rien n'a été ajouté au-delà du sujet : pas d'autre chiffrement ni de fonction de cassage dans l'application
(la force brute est expliquée ci-dessus et démontrée dans un test).

## 6. Captures d'écran

Chiffrer `Hello, World!` avec la clé 3 (les lettres utilisées sont surlignées dans la bande de l'alphabet) :

![Chiffrement](screenshots/01-encrypt.png)

Déchiffrer avec la clé `29` : l'application explique que c'est le décalage 3 et rappelle que `é` ne change pas :

![Déchiffrement](screenshots/02-decrypt.png)

## 7. Fichiers

| Fichier | Rôle |
|---|---|
| `caesar.py` / `caesar.js` | la logique du chiffre (Python / JavaScript) |
| `caesar_gui.py` | fenêtre (CustomTkinter) |
| `caesar_web.html` + `style.css` | page web (copie du thème commun `../assets/style.css`) |
| `caesar_cli.py` | version terminal |
| `alphabet_matrix.py` | table lettre → nombre (A=0 … Z=25) |
| `tests/` | `test_caesar.py`, `caesar.test.js`, `vectors.json` |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** implement the Caesar cipher (`C = (P + k) mod 26`) in a terminal tool, a desktop app and a web page, and
understand why it is weak: only 25 useful keys (brute force) and letter frequencies are preserved.

**Run:** `run.bat` / `./run.sh` (menu: GUI, web page, terminal, alphabet matrix, tests). The web page also works by
double-clicking `caesar_web.html` and needs no internet. **Test:** `run_tests.bat` / `./run_tests.sh`
(113 pytest + 102 `node --test`, both versions of the cipher share `tests/vectors.json`).

**What changed vs. the original:** accents/Arabic no longer corrupted by the GUI, case kept in the CLI, any integer
key accepted (negative, 0, 26, huge) and normalised mod 26, strict key parsing (`1e1`, `3.5`, `²`), Enter key and
fake delay bugs of the web page fixed, standalone launchers, one shared dark theme, copy button, Encrypt/Decrypt
toggle, alphabet-shift strip and tests. The original is kept in the git history.
