# TP03 — Suite de chiffrements : César + Vigenère

**Objectif :** réunir les TP01 (César) et TP02 (Vigenère) dans un seul outil pour **comparer les deux
chiffrements sur le même texte** et voir pourquoi Vigenère résiste mieux à l'analyse de fréquences.

Une seule page web (`cipher_suite.html`), double-clic, sans installation ni connexion Internet :
rien n'est envoyé nulle part, tout se passe dans le navigateur.

## 1. Le principe (expliqué simplement)

On numérote les lettres **A = 0 … Z = 25**.

| | César (TP01) | Vigenère (TP02) |
|---|---|---|
| Clé | un nombre *k* | un mot, ex. `CLE` = décalages 2, 11, 4 |
| Chiffrer | `C = (P + k) mod 26` pour **toutes** les lettres | `Cᵢ = (Pᵢ + Kᵢ) mod 26`, la clé est répétée sur le texte |
| Exemple | `HELLO` + 3 = `KHOOR` | `ATTAQUE A L'AUBE` + `CLE` = `CEXCBYG L P'CFFG` |
| Nombre de clés | 25 clés utiles | 26ᴸ pour une clé de L lettres |

Pour Vigenère, la clé n'avance **que sur les lettres** : les espaces et l'apostrophe ne « consomment » pas de
lettre de la clé (`A` + `L` = `L`, puis `L` + `E` = `P`…).

**Chaque chiffrement suit exactement les règles de son TP**, car le code est une *copie* des modules :

- `caesar.js` = copie de `01-caesar/caesar.js` : seules les lettres A–Z/a–z sont décalées, la casse est gardée,
  les accents restent tels quels (la page le signale), toute clé entière est acceptée (`29` = `3`, `-3` = `23`).
- `vigenere.js` = copie de `02-vigenere/vigenere.js` : le texte est mis en majuscules et les accents sont
  enlevés (`é` → `E`), donc **toutes** les lettres sont chiffrées ; la clé `clé` devient `CLE`.

`suite.js` fait le lien : il choisit le chiffrement, traduit les clés invalides en messages clairs et compte les
lettres. La page elle-même ne contient aucun calcul de chiffrement.

## 2. Pourquoi Vigenère est plus fort — et comment on le casse quand même

La page affiche les **fréquences des lettres** du message et du résultat, et l'**indice de coïncidence (IC)** :
la probabilité que deux lettres tirées au hasard soient identiques (≈ 0,078 en français, ≈ 0,038 pour des
lettres aléatoires).

- **César renomme les lettres** : les barres du résultat sont les mêmes, simplement décalées, et l'IC ne change
  pas. La lettre la plus fréquente du chiffré correspond à `E` : si c'est `H`, la clé est 3. Et de toute façon
  il n'y a que 25 clés à essayer (**force brute**).
- **Vigenère utilise plusieurs décalages** : avec la clé `CLE`, un même `E` devient `G`, `P` ou `I` selon sa
  position, donc les barres s'aplatissent et l'IC baisse (capture 2, clé `SECRET` : 0,088 → 0,049).
- **Mais il se casse** en deux étapes (TP02) : 1) trouver la longueur L de la clé — **Kasiski** (les
  répétitions dans le chiffré sont espacées d'un multiple de L) ou l'**IC** (en découpant le texte en L
  colonnes, chaque colonne retrouve un IC de français quand L est la bonne longueur) ; 2) chaque colonne est
  un simple César, cassé par l'analyse de fréquences.
- Une clé d'**une seule lettre** est un César : la page le signale.

## 3. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 ouvrir la page, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

On peut aussi ouvrir `cipher_suite.html` directement (double-clic).

## 4. Tester

`run_tests.bat` / `./run_tests.sh` lancent `node --test tests/suite.test.js` (**Node.js 18+**, rien à installer).
Il n'y a pas de Python dans ce TP : les chiffrements tournent dans le navigateur, donc les tests sont en JavaScript.

- Vecteurs connus : `HELLO` + 3 = `KHOOR`, `ATTAQUE A L'AUBE` + `CLE` = `CEXCBYG L P'CFFG`, `HELLO` + `KEY` = `RIJVS`.
- Cas limites : minuscules, accents, arabe, chiffres, ponctuation, espaces au début/à la fin, message vide,
  clés invalides (`3.5`, `1e1`, `abc`, vide, mot-clé sans lettre), clés 0 / 26 / 29 / négatives, clé très longue,
  aller-retour chiffrer → déchiffrer pour plusieurs clés.
- Le concept : César garde exactement le même IC, Vigenère le fait baisser sur un long texte français.
- **Résultat : 19 tests réussis.** Je me suis aussi assuré que les tests *échouent* quand on casse volontairement
  le code (8 sabotages essayés, 8 détectés : clé qui avance sur les espaces, déchiffrement inversé, modulo
  négatif, accents chiffrés par César…).
- L'interface a été vérifiée dans Chrome (Playwright) : 25 vérifications, dont « Entrée ne recharge plus la
  page », « aucune requête externe », « pas de défilement horizontal à 375 px ».

## 5. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP03: original version"> tp03 -- 03-cipher-suite`.

| Problème trouvé dans l'original | Correction |
|---|---|
| **Entrée dans le champ clé rechargeait la page** (formulaire soumis) : le message tapé était perdu | résultat en direct, plus de formulaire ni de bouton *Encrypt* |
| Changer d'onglet puis cliquer *Encrypt* tout de suite → plantage `keyword.toUpperCase is not a function` (minuteur de 150 ms) | plus de minuteur : le chiffrement choisi est lu au moment du calcul |
| Vigenère : `à`, `é` n'étaient **pas chiffrés** et la clé n'avançait pas : `été` → `édé` laisse voir le texte | règles du TP02 : majuscules + accents enlevés, toutes les lettres sont chiffrées |
| Vigenère : la clé `clé` devenait `cl` sans prévenir (le `é` était effacé pendant la frappe) | `clé` = `CLE`, la page affiche la clé utilisée et ses décalages |
| Vigenère : mot-clé limité à 50 lettres sans raison | pas de limite |
| César : clés 0, 26, −3, 29 refusées (« entre 1 et 25 ») alors qu'elles sont valides | toute clé entière, ramenée modulo 26 avec une note |
| César : `3.5` lu comme 3 et `1e1` comme 1 sans prévenir (`parseInt`, champ `type=number`) | lecture stricte de la clé (`parseKey` du TP01) |
| Messages d'erreur effacés trop tôt (minuteurs de 2 s et 5 s jamais annulés) ; faux délai de 500 ms | plus de minuteurs ni de faux délai |
| Le résultat masqué restait cliquable : *Copy* copiait un ancien résultat invisible | *Copy* copie toujours ce qui est affiché, désactivé s'il n'y a rien |
| Un long résultat débordait de sa boîte (hauteur fixe de 100 px) | la boîte grandit avec le texte |
| Message rogné (`trim()`) : espaces de début/fin perdus | message gardé tel quel |
| Polices Google (requêtes externes) et icône `/cyber-security.png` introuvable (erreur 404) | polices du système, icône intégrée : fonctionne hors ligne |
| Sur `localhost`, `runTests()` créait un 2ᵉ objet de l'application : chaque clic était traité deux fois | tests déplacés dans `tests/` (Node) |
| Code de chiffrement mélangé à l'interface (impossible à tester) | `caesar.js` / `vigenere.js` (copies des TP01/02) + `suite.js`, testés |
| `run.sh` dépendait de `../../scripts/common.sh` (ne marchait pas si on télécharge le TP seul) | lanceurs autonomes, menu avec les tests |

Ajout lié au sujet du TP : les **barres de fréquences et l'IC** du message et du résultat, pour *voir* la
différence entre les deux chiffrements (c'était le but annoncé du TP).

## 6. Captures d'écran

César, clé 3 : les barres du résultat sont celles du message décalées de 3, même IC (0,088) :

![César](screenshots/1-caesar.png)

Vigenère, clé `SECRET`, même texte : barres aplaties, IC 0,088 → 0,049 :

![Vigenère](screenshots/2-vigenere.png)

Sur téléphone (375 px), avec accents et la clé `CLE` :

![Mobile](screenshots/3-mobile-375px.png)

## 7. Fichiers

| Fichier | Rôle |
|---|---|
| `cipher_suite.html` + `style.css` | la page (thème commun copié de `assets/style.css`) |
| `caesar.js` | César, copie exacte de `01-caesar/caesar.js` |
| `vigenere.js` | Vigenère, copie exacte de `02-vigenere/vigenere.js` |
| `suite.js` | choix du chiffrement, messages d'erreur, fréquences et IC |
| `tests/suite.test.js` | tests Node |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** put the Caesar (TP01) and Vigenère (TP02) ciphers in one page to compare them on the same text.
`caesar.js` and `vigenere.js` are exact copies of the TP01/TP02 modules, so each cipher keeps its own rules;
`suite.js` picks the cipher, explains bad keys and computes letter frequencies plus the index of coincidence.
Caesar keeps the frequency profile (same IC, 25 keys → brute force); Vigenère flattens it (lower IC) but is still
broken by finding the key length (Kasiski / IC) and solving each column as a Caesar cipher.

**Run:** `run.bat` / `./run.sh` or double-click `cipher_suite.html` (offline). **Test:** `run_tests.bat` /
`./run_tests.sh` (19 `node --test` tests, mutation-checked).

**Fixed vs. the original:** Enter reloaded the page and lost the message, a tab-switch race crashed Vigenère,
accented letters leaked unencrypted, `clé` was silently cut to `cl`, valid Caesar keys (0, 26, −3, 29) were refused
while `3.5`/`1e1` were misread, error timers and a fake delay, a hidden stale result could be copied, output overflow,
external fonts and a 404 icon, double event handlers on localhost, and a launcher that depended on a parent folder.
