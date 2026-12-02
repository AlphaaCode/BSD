# TP06 — Messagerie v3 : quatre chiffrements (port 8763)

**Objectif :** ajouter à la messagerie du TP05 les deux grandes familles de chiffrements classiques qui
manquaient : la **substitution** générale et la **transposition**. Le relais ne change pas : le serveur ne voit
toujours que le chiffré.

- `server_4ciphers.py` : le relais WebSocket du TP05, sur **ws://localhost:8763**, qui accepte quatre noms de chiffrement.
- `sender_4ciphers.html` / `receiver_4ciphers.html` : César, Vigenère, Substitution, Transposition.

## 1. Le principe (expliqué simplement)

Un chiffrement classique fait l'une de ces deux choses au texte :

| Famille | Ce qu'elle fait | Ici |
|---|---|---|
| **Substitution** | **remplace** chaque lettre par une autre ; les lettres restent à leur place | César (un seul décalage), Vigenère (plusieurs décalages), **substitution monoalphabétique** |
| **Transposition** | **déplace** les caractères ; aucun caractère n'est changé | **transposition par colonnes** |

### Substitution monoalphabétique (`substitution.js`)

La clé est un **alphabet mélangé** : A devient sa 1ʳᵉ lettre, B sa 2ᵉ, etc.

```
clair   A B C D E F G H I J K L M N O P Q R S T U V W X Y Z
chiffré P H Q G I U M E A Y L N O F D X J K R C V S T Z W B      HELLO -> EINND
```

- Il y a **26! ≈ 4 × 10²⁶** alphabets possibles (≈ 2⁸⁸) : impossible de tous les essayer, contrairement aux
  25 clés de César.
- Mais **chaque lettre devient toujours la même lettre** : les fréquences sont juste « renommées ». En français,
  E représente environ 15 % des lettres ; la lettre la plus fréquente du chiffré est donc très probablement E,
  puis on devine A, S, I, N… avec les lettres doubles (`LL` → `NN`) et les petits mots (`LE`, `DE`, `ET`).
  C'est l'**analyse de fréquences** (Al-Kindi, IXᵉ siècle) : beaucoup de clés ne suffit pas.
- La clé doit utiliser **chaque lettre une seule fois** : si deux lettres devenaient `A`, le destinataire ne
  saurait pas laquelle c'était. La page le vérifie et dit quelles lettres manquent ou sont en double.
- Mêmes règles de texte que Vigenère (TP02) : majuscules, accents enlevés (é → E), le reste est recopié.

### Transposition par colonnes (`transposition.js`)

On écrit le texte en lignes sous le mot-clé, puis on lit les **colonnes** dans l'ordre alphabétique des lettres
du mot-clé (lettres égales : de gauche à droite).

```
Z E B R A S      ordre de lecture : A (col. 5), B (3), E (2), R (4), S (6), Z (1)
W E A R E D
I S C O V E      WEAREDISCOVEREDFLEEATONCE  ->  EVLN ACDT ESEA ROFO DEEC WIREE
R E D F L E
E A T O N C
E
```

- **Aucun caractère n'est modifié**, ils changent seulement de place. Tous les caractères bougent (espaces,
  chiffres, accents, majuscules) et rien n'est ajouté : le déchiffrement redonne **exactement** le texte tapé.
- Faiblesse : les lettres restent celles du français, avec leurs fréquences (même **indice de coïncidence**
  ≈ 0,078 que le texte clair). C'est ainsi qu'on reconnaît une transposition. On l'attaque en essayant les
  nombres de colonnes possibles et en remettant les colonnes côte à côte jusqu'à voir des mots (anagrammes).
  Un message court se devine même directement : `RDV` et `14h` sont toujours là, juste mélangés.

### Combiner les deux

Une substitution seule cache les lettres mais garde leur position ; une transposition seule garde les lettres
mais casse leur position. Les chiffrements modernes (AES) enchaînent les deux sur de nombreux tours : c'est la
**confusion** (substitution) et la **diffusion** (permutation) de Shannon (1949).

### Ce que voit le serveur

Exactement comme au TP05 : la page n'envoie que `{"type":"message","cipher":...,"ciphertext":...}`, le serveur
reconstruit chaque message avec ces seuls champs et **affiche tout ce qu'il reçoit**. Test avec les quatre
chiffrements : son journal contient `KHOOR`, `CEXCBYG L P'CFFG`, `EINND`, `EVLNACDTESEAROFODEECWIREE`… et jamais
`HELLO`, `ATTAQUE`, `WEAREDISCOVERED`, ni une clé (`PHQGIUMEAY…`, `ZEBRAS`).
Il voit les **métadonnées** (qui, quand, longueur, chiffrement utilisé). Avec une transposition il voit en plus
**toutes les lettres du message**, dans le désordre.

## 2. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 serveur + les deux pages, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Il faut **Python 3.9+**. Au premier lancement, le lanceur crée `.venv` et installe `websockets`. Le serveur
démarre et, **dès que le port 8763 répond**, ouvre l'expéditeur et le destinataire (`server_4ciphers.py --open`).
La fenêtre du serveur montre tout ce qu'il reçoit ; **Ctrl+C** l'arrête.

Clés par défaut (les mêmes des deux côtés) : César `3`, Vigenère `CLE`, Substitution
`PHQGIUMEAYLNOFDXJKRCVSTZWB`, Transposition `ZEBRAS`. Changer une clé sur le destinataire montre ce qu'obtient
quelqu'un qui n'a pas la bonne.

## 3. Tester

`run_tests.bat` / `./run_tests.sh` installent `pytest` dans `.venv` puis lancent :

- `tests/ciphers.test.js` (15 tests, `node --test`) : substitution (`HELLO` → `EINND`, alphabet complet,
  accents, aller-retour avec arabe et émoji, clé en minuscules / avec espaces, clés refusées : vide, trop courte,
  lettre en double) ; transposition (exemple **ZEBRAS** de référence → `EVLNACDTESEAROFODEECWIREE`, un exemple
  calculé à la main, espaces / `_` / accents conservés, aller-retour pour 7 clés × 26 longueurs, lettres répétées
  dans le mot-clé, émoji jamais coupé) ; messages de `suite.js`.
- `tests/suite.test.js` (19 tests) : César et Vigenère, mêmes tests que les TP03–TP05.
- `tests/relay.test.js` (12 tests) : les trames, dont les quatre noms de chiffrement, et la reconnexion.
- `tests/test_server.py` (**24 tests pytest**) : le relais du TP05 (vrai serveur sur un port libre, vrais clients)
  plus un test qui relaie les quatre chiffrements.
- **Résultat : 70 tests réussis.** Sabotages volontaires : 11 essayés, 11 détectés (ordre des colonnes, lettres
  répétées, émoji coupé, alphabet avec doublon accepté, déchiffrement inversé, noms de chiffrement…).
- Testé aussi dans Chrome (Playwright) avec le vrai serveur : 22 vérifications (les quatre chiffrements de bout en
  bout, mauvaises clés, trames capturées, journal du serveur, XSS, redémarrage du serveur, 375 px).

## 4. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP06: original version"> tp06 -- 06-messenger-v3-4-ciphers`.

| Problème trouvé dans l'original | Correction |
|---|---|
| **Les trames contenaient le texte clair et la clé** (`original`, `key` : pour la substitution, tout l'alphabet secret). Le serveur les relayait et affichait la clé dans sa fenêtre | la page n'envoie que `cipher` + `ciphertext`, le serveur ne relaie que ces champs (comme au TP05) |
| Le destinataire déchiffrait avec la clé reçue dans la trame | il tape **ses** clés, une par chiffrement |
| Substitution : **aucune vérification de la clé**. Clé `ABC` + `XYZ` → `undefinedundefinedundefined` relayé et affiché « ✓ Decrypted » ; clé `ABC` + `xyz` → erreur JavaScript, message perdu sans rien dire ; clé `AAAA…A` → `HELLO` devient `AAAAA`, impossible à déchiffrer ; un chiffre dans la clé faussait le déchiffrement (`ABC` → `1BC` → `1BC`) | `parseKey` : 26 lettres, chacune une fois, avec un message qui dit lesquelles manquent ou sont en double ; envoi bloqué tant que la clé est fausse |
| Transposition : **espaces et retours à la ligne supprimés**, et tous les `_` effacés au déchiffrement (`RDV à 14h_30, salle B` → `RDVà14h30,salleB`) ; remplissage avec des `_` visibles | tous les caractères sont transposés, rien n'est ajouté ni enlevé : aller-retour exact (testé) |
| Accents non chiffrés en César, Vigenère et Substitution (`Attaque à l'aube` → `Pccpjvi à n'pvhi`) | règles du TP02 (é → E) pour Vigenère et Substitution, du TP01 pour César |
| Vigenère : un chiffre dans le mot-clé donnait des symboles (`HELLO WORLD` + `KEY1` → `RIJ<Y AMBVH`, puis `HEL<O QIDLX` au déchiffrement) | seules les lettres du mot-clé comptent (TP02) |
| César : `3.5` lu comme 3, plage 1–25 affichée mais pas vérifiée | règles du TP01 (toute clé entière, lecture stricte) |
| Changer de chiffrement **effaçait la clé tapée** (remise à la valeur par défaut) | un champ par chiffrement : chaque clé est gardée |
| **XSS** : messages insérés avec `innerHTML` dans les deux pages (vérifié : `<img onerror>` exécuté des deux côtés) | `textContent` partout (testé) |
| Serveur : pas de réponse à l'expéditeur (« ✓ Sent » toujours affiché), `except Exception` général, **plantage au démarrage** dès que la sortie va dans un fichier (`UnicodeEncodeError` sur l'émoji 🔐), `asyncio.gather`, trace Python si le port est pris | serveur du TP05 : accusés `sent` / `error`, validation claire, sortie qui ne plante jamais, `broadcast()`, message clair |
| `alert()`, message rogné (`trim()`), icône introuvable (`/messengerV3/alpha_chat_logo (2).png`, 404) | messages dans la page, texte envoyé tel quel, logo local en icône et en en-tête, thème commun, 375 px |
| `run.bat` / `run.sh` dépendaient de `../../scripts` | lanceurs autonomes (`.venv`, attente du port, deux pages, menu de tests, pause en cas d'erreur) |

## 5. Captures d'écran

L'expéditeur (transposition choisie) : l'ordre de lecture des colonnes est affiché, l'aperçu montre la trame
exacte que reçoit le serveur, chaque message envoyé indique s'il a été remis :

![Expéditeur](screenshots/1-sender.png)

Le destinataire : un message par chiffrement, ce que le serveur a relayé puis ce que donnent *ses* clés :

![Destinataire](screenshots/2-receiver.png)

Sur un téléphone (375 px), substitution : les accents sont enlevés avant de chiffrer et la page l'explique :

![Mobile 375 px](screenshots/3-mobile-375px.png)

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `server_4ciphers.py` | le relais WebSocket (celui du TP05 : validation, relais, journal) |
| `sender_4ciphers.html` / `receiver_4ciphers.html` + `style.css` | les deux pages (thème commun) |
| `substitution.js` / `transposition.js` | les deux nouveaux chiffrements |
| `caesar.js` / `vigenere.js` | copies des TP01 / TP02 |
| `suite.js` | choisit le chiffrement, explique la clé, transforme les erreurs en messages clairs |
| `relay.js` | côté navigateur : trames, connexion avec reconnexion automatique |
| `tests/` | `ciphers.test.js`, `suite.test.js`, `relay.test.js` (node), `test_server.py` (pytest) |
| `requirements.txt` / `requirements-dev.txt` / `pytest.ini` | dépendances et réglage de pytest |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** add the two other classical families to the messenger. **Substitution** replaces letters (Caesar,
Vigenère, and a monoalphabetic substitution whose key is a 26-letter alphabet: 26! ≈ 4·10²⁶ keys, so no brute
force, but frequency analysis breaks it because each letter always maps to the same letter). **Transposition**
moves characters without changing them (columnar transposition in the alphabetical order of the keyword; the
letter frequencies and the IC stay those of French, which is how it is detected and attacked). AES combines both
(Shannon's confusion and diffusion). The TP05 relay is reused on `ws://localhost:8763`; the server sees and logs
ciphertext only.

**Run:** `run.bat` / `./run.sh`. **Test:** `run_tests.bat` / `./run_tests.sh`: 24 pytest + 46 `node --test`
(70 total, 11/11 mutations caught), plus 22 Playwright checks against the real server.

**Fixed vs. the original:** plaintext and key sent in every frame (and the key logged); the receiver used the
key from the frame; no substitution key check (`undefined` output, crash, irreversible duplicate letters);
transposition dropped spaces, newlines and `_`; accents left unencrypted; digits in a Vigenère key produced
symbols; switching cipher wiped the typed key; XSS; the server issues already fixed in TP05; `alert()`, `trim()`,
broken favicon, launchers depending on a parent folder.
