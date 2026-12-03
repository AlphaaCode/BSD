# TP05 — Messagerie v2 : un vrai serveur relais WebSocket (port 8762)

**Objectif :** faire passer la messagerie du TP04 sur un **vrai réseau**, avec un **serveur au milieu**.
Le serveur relaie les messages entre les navigateurs, mais **ne doit jamais voir le texte clair ni la clé**.

- `server.py` : le relais Python (`websockets`) sur **ws://localhost:8762**.
- `sender_websocket.html` : l'expéditeur chiffre (César ou Vigenère) **dans le navigateur** puis envoie.
- `receiver_websocket.html` : le destinataire reçoit le chiffré et le déchiffre avec **sa** clé.

## 1. Le principe (expliqué simplement)

C'est le principe du **chiffrement de bout en bout** (*end-to-end*) avec un **relais non fiable** : on chiffre
chez l'expéditeur, on déchiffre chez le destinataire, et entre les deux personne n'a la clé, **même pas le serveur**.

```
navigateur A                        server.py (relais)                     navigateur B
"HELLO" --César 3--> {"type":"message",          --> ajoute l'heure -->  {"cipher":"caesar",
                      "cipher":"caesar",              et renvoie à          "ciphertext":"KHOOR",
                      "ciphertext":"KHOOR"}           tous les AUTRES       "time":"..."}  --César 3--> "HELLO"
```

- La page n'envoie **que** `type`, `cipher`, `ciphertext`. La clé a été convenue à l'avance (de vive voix…) et
  ne passe jamais par le réseau.
- Le serveur **reconstruit** chaque message à partir de ces trois champs (+ l'heure). Même si un client buggé
  envoyait le texte clair ou la clé, ces champs ne seraient **jamais retransmis** aux autres (testé).
- **Preuve :** le serveur affiche dans sa fenêtre **tout ce qu'il reçoit**. Pour `HELLO` (César 3) puis
  `Attaque à l'aube` (Vigenère `CLE`), son journal contient exactement :

  ```
  < received: {"type":"message","cipher":"caesar","ciphertext":"KHOOR"}
  > relayed to 1 client(s)
  < received: {"type":"message","cipher":"vigenere","ciphertext":"CEXCBYG L P'CFFG"}
  > relayed to 1 client(s)
  ```

  Ni `HELLO`, ni `ATTAQUE`, ni `CLE` : vérifié automatiquement (pytest, et Playwright avec les vraies pages qui
  capture les trames réellement envoyées par le navigateur).
- Le serveur répond à l'expéditeur : `{"type":"sent","delivered":2}` (remis à 2 clients) ou
  `{"type":"error","message":"..."}`. L'expéditeur affiche donc « Delivered ✓ », « Not delivered: nobody else is
  connected » ou la raison du refus, au lieu d'un faux « Sent ».

### Ce que voit le serveur (ou un espion sur le réseau), et ce qu'il ne voit pas

| Il voit (les **métadonnées**) | Il ne voit pas |
|---|---|
| qui est connecté et quand, combien de clients | le texte clair |
| l'heure de chaque message, le chiffrement utilisé (Kerckhoffs : ce n'est pas un secret) | la clé |
| la **longueur** du message (César et Vigenère gardent la longueur et les espaces) | |

**Les limites** (ce qu'un attaquant peut quand même faire) :

- Le chiffré est relayé à **tous** les clients connectés : n'importe qui qui se connecte au port 8762 le reçoit.
  Ce n'est pas grave *si* le chiffrement tient… mais ici il ne tient pas : un César se casse en **25 essais**
  (force brute), un Vigenère par **Kasiski / indice de coïncidence** (TP02) dès que le message est assez long.
  Le TP07 montre exactement cette attaque avec une page « hacker ».
- `ws://` n'est pas chiffré (il faudrait `wss://`, c'est-à-dire TLS) : sur un vrai réseau, un espion verrait les
  mêmes trames que le serveur. Ici tout reste sur `localhost`.
- Pas d'authentification : n'importe qui peut envoyer un message en se faisant passer pour un autre (TP08).
- Le serveur ne garde rien : un message envoyé quand le destinataire n'est pas connecté est perdu (l'expéditeur le
  voit : « Not delivered »).

### Robustesse du serveur

Une trame invalide (pas du JSON, mauvais type, chiffrement inconnu, chiffré vide, plus de 10 000 caractères, trame
binaire) reçoit une **erreur claire** et la connexion **reste utilisable**. Une trame de plus de 64 Ko est coupée
par `websockets` (code **1009** « message too big ») : seul ce client est déconnecté, les autres continuent. Un
client qui disparaît au milieu d'un envoi ne bloque personne (`broadcast()` n'attend pas les clients lents ou
partis). Les pages se **reconnectent toutes seules** si le serveur redémarre (1 s, 2 s, 4 s, 8 s, puis 10 s).

## 2. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 serveur + les deux pages, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Il faut **Python 3.9+**. Au premier lancement, le lanceur crée `.venv` et installe `websockets` (il faut Internet
une fois). Le serveur démarre, et **dès que le port 8762 répond** il ouvre l'expéditeur et le destinataire dans le
navigateur (`server.py --open`). La fenêtre du serveur montre tout ce qu'il reçoit ; **Ctrl+C** l'arrête.

Les pages marchent dans n'importe quel navigateur (et dans plusieurs navigateurs à la fois : tout passe par le
serveur). Le bandeau en haut indique l'état de la connexion et le nombre de clients connectés.

## 3. Tester

`run_tests.bat` / `./run_tests.sh` installent `pytest` dans `.venv` puis lancent :

- `tests/test_server.py` (**23 tests pytest**) : un **vrai serveur** sur un port libre choisi par le système (jamais
  le 8762, on peut tester pendant que la messagerie tourne) et de **vrais clients WebSocket** : deux et trois
  clients, l'expéditeur ne reçoit pas son propre message, seuls `cipher` / `ciphertext` / `time` sont relayés, le
  journal du serveur ne contient que le chiffré, arabe et accents, 11 trames invalides, trame géante (1009),
  client coupé au milieu de 50 messages, déconnexion / reconnexion, compteur de clients, port déjà pris, `--open`,
  et le vrai script lancé avec une sortie qui ne sait pas afficher l'arabe.
- `tests/relay.test.js` (11 tests) et `tests/suite.test.js` (19 tests, les chiffrements du TP03) avec
  `node --test` (**Node.js 18+**) : trames envoyées, lecture robuste des trames reçues, reconnexion automatique
  (avec un faux WebSocket et un faux minuteur), `HELLO` + 3 = `KHOOR`, `ATTAQUE A L'AUBE` + `CLE` = `CEXCBYG L P'CFFG`.
- **Résultat : 53 tests réussis.** Sabotages volontaires de `server.py` et `relay.js` : 13 essayés, 13 détectés
  (champs en trop relayés, message renvoyé à l'expéditeur, limite de taille, journal désactivé, reconnexion…).
- Testé aussi de bout en bout dans Chrome (Playwright) avec le vrai serveur : 21 vérifications (trames capturées,
  journal du serveur, accusé de réception, XSS, mauvaise clé, redémarrage du serveur, 375 px).

## 4. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP05: original version"> tp05 -- 05-messenger-v2-websocket`.

| Problème trouvé dans l'original | Correction |
|---|---|
| **Les trames contenaient le texte clair et la clé** : `{"type":"encrypted_message","original":"HELLO","encrypted":"KHOOR","method":"caesar","key":"3",...}`. Le serveur les relayait à tout le monde et **affichait la clé** dans sa fenêtre | la page n'envoie que `cipher` + `ciphertext` ; le serveur reconstruit le message avec ces seuls champs (tests pytest + capture des trames dans Chrome) |
| Le destinataire déchiffrait avec `msg.key`, la clé reçue avec le message | le destinataire tape **sa** clé ; mauvaise clé = charabia |
| Aucune réponse du serveur : « ✓ Sent via WebSocket » s'affichait même quand personne n'était connecté, et même quand le serveur avait coupé la connexion (message de 2 Mo, code 1009) | accusé `sent` avec le nombre de destinataires, `error` avec la raison ; limite de 10 000 caractères vérifiée **avant** l'envoi |
| Trames invalides gérées seulement par un `except Exception` général (erreurs du type `'list' object has no attribute 'get'`) | validation explicite (`check_frame`) avec un message clair par cas ; la connexion reste ouverte |
| Le serveur **plantait au démarrage** (`UnicodeEncodeError` sur un émoji) dès que sa sortie allait dans un fichier ; même risque pour un message en arabe | sortie en `backslashreplace` : un caractère impossible à afficher devient `م` au lieu de tuer le serveur (testé) |
| **XSS** : messages affichés avec `innerHTML` dans les deux pages | `textContent` partout (testé dans Chrome) |
| Relais avec `asyncio.gather` sur tous les clients | `broadcast()` de `websockets` : un client lent ou parti ne bloque pas les autres |
| Port 8762 déjà pris : longue trace Python | message clair « is the server already running in another window? » |
| Port 8762 pris par **un autre programme** (ex. un ancien serveur de messagerie) : les pages affichaient « Connected », le message restait sur « Sending... » et rien n'arrivait | si le serveur ne parle pas le protocole du relais dans les 2 s, la page affiche « this is not the TP05 relay: another program is using port 8762 » et bloque l'envoi (testé) |
| Chiffrements recopiés dans les pages : César `3.5` lu comme 3 et clés limitées à 1–25 ; Vigenère sans `à`, `é` et clé `clé` refusée ; `alert()` ; message rogné (`trim()`) | modules du TP03 (règles TP01/TP02, mêmes tests), messages dans la page, texte envoyé tel quel |
| Icône introuvable (404), logo `alpha_chat_logo.jpg` inutilisé, styles différents du reste | logo en icône et en en-tête, thème commun (`style.css`), lisible à 375 px |
| `run.bat` / `run.sh` dépendaient de `../../scripts` | lanceurs autonomes : `.venv`, attente du port, ouverture des deux pages, menu de tests, pause en cas d'erreur |

Ce qui marchait déjà dans l'original : la reconnexion automatique après un redémarrage du serveur, et les autres
clients continuaient à recevoir quand un client était coupé.

## 5. Captures d'écran

L'expéditeur : la clé reste dans la page, l'aperçu montre la trame exacte que reçoit le serveur, chaque message
envoyé indique s'il a été remis :

![Expéditeur](screenshots/1-sender.png)

Le destinataire : ce que le serveur a relayé (tout ce qu'il voit), puis ce que donne *sa* clé :

![Destinataire](screenshots/2-receiver.png)

Serveur arrêté : la page le dit, désactive l'envoi et se reconnecte toute seule quand il revient :

![Serveur arrêté](screenshots/3-server-down.png)

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `server.py` | le relais WebSocket (validation, relais, journal) |
| `sender_websocket.html` / `receiver_websocket.html` + `style.css` | les deux pages (thème commun) |
| `relay.js` | côté navigateur : trames envoyées / reçues, connexion avec reconnexion automatique |
| `caesar.js` / `vigenere.js` / `suite.js` | les chiffrements, copies du TP03 |
| `tests/` | `test_server.py` (pytest), `relay.test.js`, `suite.test.js` (node) |
| `requirements.txt` / `requirements-dev.txt` / `pytest.ini` | dépendances (`websockets`, `pytest`) et réglage de pytest |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** the TP04 messenger over a real network: `server.py` is a WebSocket relay on `ws://localhost:8762`, the
sender encrypts in the browser and the receiver decrypts with its own key (end-to-end encryption, untrusted relay).
Pages send only `{type, cipher, ciphertext}`; the server rebuilds each message from those fields plus a timestamp,
so a plaintext or key can never be forwarded. The server prints every frame it receives, which shows it sees only
ciphertext (checked by pytest and by capturing the browser's real frames). It still sees metadata (who, when,
length, cipher name), relays to anyone who connects, uses unencrypted `ws://`, has no authentication, and the
ciphers themselves fall to brute force (Caesar) or Kasiski/IC (Vigenère).

**Run:** `run.bat` / `./run.sh` (creates `.venv`, starts the server, opens both pages once the port answers).
**Test:** `run_tests.bat` / `./run_tests.sh`: 23 pytest relay tests on a free port + 30 `node --test` tests
(53 total, 13/13 mutations caught), plus a 21-check Playwright run against the real server.

**Fixed vs. the original:** frames carried the plaintext and the key (relayed and logged), the receiver used the
key from the frame, no ack so "Sent" was shown even when nothing was delivered, generic exception handling, the
server crashed on emoji when its output was redirected, XSS through `innerHTML`, `asyncio.gather` broadcast,
unclear port-in-use error, TP01/TP02 cipher bugs, broken favicon, launchers depending on a parent folder.
