# TP2 — CryptoBox : Vigenère (chiffrement + casseur)

**Yazid Bensefia** · M2 Bio-informatique · USTHB · *Bio et sécurisation de données* · groupe 15

Suite de l'outil CryptoBox de la séance 1 (César), même langage (Python + page web en JavaScript).
Tout est codé à la main, **sans bibliothèque de cryptographie**.

| Fichier | Rôle |
|---|---|
| `vigenere.py` | Module Python : normalisation, chiffrement, déchiffrement, casseur, recherche de longueur |
| `vigenere.js` | Le même module en JavaScript (utilisé par la page web) |
| `vigenere_web.html` | Interface graphique : 3 onglets (A · Chiffrer/Déchiffrer, B · Casseur, Bonus) |
| `vigenere_cli.py` | Version terminal (menu) |
| `challenges/` | Les deux textes chiffrés de mon sujet |
| `tests/` | Tests automatiques (pytest + node) |

## Lancer l'outil

- **Windows** : double-clic sur `run.bat`, puis `1` (page web) ou `2` (terminal). Tests : `run_tests.bat`.
- **Linux / macOS** : `./run.sh` (tests : `./run_tests.sh`)
- Ou directement : ouvrir `vigenere_web.html` dans un navigateur, ou `python vigenere_cli.py`.

Aucune installation : Python 3.9+ (bibliothèque standard). Les tests utilisent `pytest` (installé par `run_tests.bat`)
et Node.js 18+ pour les tests JavaScript.

Dans le terminal, pour les longs textes, on peut donner un chemin de fichier : `challenges/flag_casseur.txt`.

## Partie A — Module Vigenère

### Principe
La clé est répétée sous le message ; chaque lettre est décalée de la lettre de clé correspondante
(A = 0, B = 1, …, Z = 25) :

    chiffrer   : C = (P + K) mod 26
    déchiffrer : P = (C − K) mod 26

### Conventions (comme demandé dans le sujet)
1. **Majuscules, accents retirés** — `normalize()` : `unicodedata.normalize("NFD")` sépare « é » en « e » + accent,
   puis on supprime les accents (catégorie Unicode `Mn`). `Clé à l'école` → `CLE A L'ECOLE`.
2. **Espaces, chiffres, ponctuation recopiés tels quels.**
3. **La clé n'avance que sur les lettres** : le compteur `k` de la clé n'est incrémenté que lorsqu'on traite une lettre.

```python
for c in normalize(text):
    if c in ALPHABET:
        p = ALPHABET.index(c)
        out.append(ALPHABET[(p + direction * shifts[k % len(shifts)]) % 26])
        k += 1                    # la clé avance seulement ici
    else:
        out.append(c)             # recopié tel quel
```
`direction = +1` pour chiffrer, `−1` pour déchiffrer : une seule fonction pour les deux.

### Vérification avec les exemples du sujet
| Clé | Clair | Attendu | Obtenu |
|---|---|---|---|
| CLE | `ATTAQUE A L'AUBE` | `CEXCBYG L P'CFFG` | ✔ |
| TP | `LA CLE, 14H` | `EP VAX, 14W` | ✔ |

(bouton « Exemples du sujet » dans la page web, option 5 dans le terminal)

## Partie B — Casseur de Vigenère

Entrée : un texte chiffré en français assez long + la longueur `L` de la clé.

1. `letters_only()` : on ne garde que les lettres (espaces, ponctuation, retours à la ligne ignorés).
2. `columns()` : on découpe en `L` colonnes — colonne *i* = lettres *i, i+L, i+2L…* (`s[i::L]`).
   Chaque colonne a été chiffrée avec **la même lettre de clé** : c'est un simple César.
3. Dans chaque colonne, la lettre la plus fréquente (`Counter.most_common`) correspond à un **E** chiffré,
   car E est la lettre la plus fréquente en français (~15 %).
4. Décalage = lettre − E (mod 26, donc + 26 si négatif). La lettre de clé est la lettre de ce rang.
5. On assemble les `L` lettres → la clé, puis on vérifie en déchiffrant avec la partie A.

Le casseur fonctionne sur **n'importe quel** texte français assez long : les tests le vérifient en chiffrant un
autre texte avec les clés `CLE`, `SECRET`, `BIOINFO`, `USTHBALGER` et en retrouvant chaque clé.

**Limite :** sur un texte trop court, la lettre la plus fréquente d'une colonne n'est pas forcément E et une lettre
de clé peut être fausse.

## Bonus — longueur inconnue

On essaie `L = 2 … 10`. Pour chaque L, on calcule l'**indice de coïncidence** moyen des colonnes
(probabilité que deux lettres prises au hasard dans la colonne soient identiques) :

- ≈ **0,078** si la colonne est un français décalé (bonne longueur),
- ≈ **0,038** si les lettres sont mélangées (mauvaise longueur).

Les multiples de la bonne longueur donnent aussi un texte lisible (2L, 3L…). On garde donc **la plus petite** longueur
dont l'indice est proche du meilleur (≥ 85 %). La page web affiche le tableau et le début de chaque déchiffrement
pour voir que seule la bonne longueur donne du français.

## Résultats de mon sujet (groupe 15)

| Challenge | Méthode | Résultat |
|---|---|---|
| Flag Vigenère (`TOZPLBYB`, clé `MVUCFSX`) | partie A, déchiffrer | **`HTFNGJBP`** |
| Flag casseur (L = 10) | partie B | clé **`DYWZZUBEHU`** — « LE MATIN, LE MARCHE DE LA VILLE SE REMPLIT TRES VITE… » |
| Bonus (L inconnue) | L = 2 … 10 | **L = 8**, clé **`XAUTISRA`** — « LORSQU'UN ORDINATEUR PORTABLE EST VOLE… » |

Pour le bonus, IC moyen : L = 8 → 0,079 ; toutes les autres longueurs entre 0,042 et 0,058.

## Captures d'écran

**Partie A** — chiffrement avec la bande qui montre la lettre de clé sous chaque lettre (la clé saute les espaces) :

![Partie A](screenshots/1-chiffrer.png)

**Partie B** — casseur : lettre la plus fréquente de chaque colonne → lettre de clé :

![Partie B](screenshots/2-casseur.png)

**Bonus** — L = 2 à 10, la ligne verte est la bonne longueur :

![Bonus](screenshots/3-longueur-inconnue.png)

## Tests

`run_tests.bat` / `./run_tests.sh`, ou :

```bash
python -m pytest tests          # 6 tests Python
node --test tests/vigenere.test.js   # 3 tests JavaScript
```

Ils vérifient : les exemples du sujet, la suppression des accents, l'aller-retour chiffrer/déchiffrer,
le refus d'une clé sans lettre, le casseur sur d'autres clés, et les trois réponses du challenge.

## Ce qui a changé par rapport à la version d'origine

Version d'origine = commit `TP02: original version` (`git diff <ce commit> tp02 -- 02-vigenere`).

| Avant | Après |
|---|---|
| Pas de passage en majuscules ni de suppression des accents ; un « é » donnait un caractère illisible | `normalize()` : majuscules + accents retirés, comme demandé |
| Les minuscules restaient en minuscules | Tout est en majuscules (convention du sujet) |
| Une clé avec accent ou espace (« Sécurité ») était refusée ou cassait | La clé est normalisée ; seules ses lettres comptent ; clé sans lettre → message d'erreur |
| Pas de casseur (partie B) | `break_key()` : colonnes + lettre la plus fréquente = E |
| Pas de recherche de longueur | `guess_length()` / `best_length()` : L = 2 … 10 avec l'indice de coïncidence |
| Code de chiffrement dupliqué (une fonction pour chiffrer, une pour déchiffrer) | Une seule fonction avec `direction = ±1` |
| Logique mélangée à l'interface, pas de tests | Module séparé (`vigenere.py` / `vigenere.js`), 9 tests |
| Interface : chiffrer/déchiffrer seulement | 3 onglets (A, B, Bonus), bande de clé, cartes de colonnes, tableau des longueurs, copier |

## English summary

TP2 of the CryptoBox tool: hand-written Vigenère encryption/decryption following the subject's conventions
(uppercase, accents removed, non-letters copied, key advances only on letters), an automatic breaker for a known key
length (most frequent letter of each column = encrypted E), and a bonus that finds an unknown length (L = 2..10, index
of coincidence). Web UI (`vigenere_web.html`) and terminal version share the same algorithm (`vigenere.js` /
`vigenere.py`); 6 Python + 3 JavaScript tests. Group 15 results: `HTFNGJBP`, key `DYWZZUBEHU`, bonus L = 8 key `XAUTISRA`.
