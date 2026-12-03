# TP08 — Messagerie v5 : comptes et hachage des mots de passe (port 8766)

**Objectif :** savoir **qui** parle. Pour discuter il faut maintenant un **compte** (nom d'utilisateur + mot de
passe). Le serveur doit vérifier les mots de passe **sans jamais les garder**. On peut écrire à tout le monde
(« Everyone ») ou en privé à une personne, et les messages restent chiffrés de bout en bout (TP05–TP07).

- `server_v5.py` : le serveur WebSocket, sur **ws://localhost:8766** (comptes, sessions, messages, historique).
- `accounts.py` : la partie « mots de passe » du serveur (hachage, vérification, écriture sûre de `users.json`).
- `client_v5.html` : la page « Alpha Chat » (connexion / inscription, puis le chat).

## 1. Le principe (expliqué simplement)

### Ne jamais garder un mot de passe

Le serveur doit pouvoir dire « c'est le bon mot de passe » sans le connaître. Il garde à la place une
**empreinte** (un *hash*) : une fonction facile à calculer dans un sens et impossible à inverser. À la
connexion, il recalcule l'empreinte du mot de passe tapé et compare.

```
users.json  "alice": { "password": { "algorithm": "pbkdf2_sha256", "iterations": 600000,
                                     "salt": "9c1e…(16 octets aléatoires)", "hash": "4f0a…(32 octets)" } }
```

Trois idées, chacune contre une attaque précise :

| Idée | Contre quoi | Comment |
|---|---|---|
| **Sel** aléatoire, différent pour chaque compte | les **tables précalculées** (*rainbow tables*) et les mots de passe identiques | 16 octets tirés avec `secrets` (pas `random`, prévisible). Deux comptes avec le même mot de passe ont deux empreintes différentes : l'attaquant doit attaquer chaque compte séparément |
| Hachage **lent** : PBKDF2-HMAC-SHA256, **600 000 tours** | le **vol de `users.json`** suivi d'essais en masse (hors ligne) | Un seul SHA-256 (l'original) : **≈ 440 000 essais par seconde** sur un cœur, en Python (des milliards sur une carte graphique). PBKDF2 à 600 000 tours : **≈ 0,57 s par essai** (mesuré ici), soit ≈ 250 000 fois plus lent. Pour l'utilisateur, une demi-seconde à la connexion ne gêne pas. 600 000 est la valeur conseillée par l'OWASP (2023) ; le TP demandait au moins 200 000 |
| Comparaison en **temps constant** : `hmac.compare_digest` | la mesure du **temps de réponse** | `==` s'arrête au premier caractère différent : le temps de réponse dirait combien de caractères étaient justes. `compare_digest` prend toujours le même temps |

Les règles : nom d'utilisateur de 3 à 20 lettres (tous alphabets), chiffres, `_ - .`, sans espace, unique sans
tenir compte des majuscules (`Alice` = `alice`). Mot de passe d'au moins 8 caractères, jamais raccourci : la
longueur compte plus que les symboles imposés (recommandation NIST). La page vérifie pour expliquer tout de
suite ; **c'est le serveur qui décide**.

### Les anciens comptes (SHA-256) continuent de marcher

Le `users.json` de l'original contient `password_hash` = SHA-256(mot de passe + sel). On ne peut pas le convertir
en PBKDF2 : il faudrait connaître le mot de passe. On le convertit donc **au moment de la connexion**, le seul
moment où le serveur a le mot de passe sous la main : il vérifie avec l'ancienne méthode, puis remplace l'entrée par
une empreinte PBKDF2 (`* password hash of moh upgraded to PBKDF2` dans le journal). Limite : un compte qui ne se
reconnecte jamais garde son ancienne empreinte ; dans un vrai service on finirait par lui imposer un nouveau mot de
passe.

### Écrire `users.json` sans jamais le casser

L'original faisait `open("users.json", "w")` puis écrivait : le fichier est **vidé d'abord**. Un arrêt au mauvais
moment laisse un fichier à moitié écrit. Vérifié : au démarrage suivant, le serveur ne pouvait pas le lire, repartait
d'une base vide, et **la première inscription écrasait le fichier : tous les comptes étaient perdus**.

Maintenant (`accounts.write_json_atomic`) : 1. tout est écrit dans un **fichier temporaire** du même dossier ;
2. `fsync` force l'écriture sur le disque ; 3. `os.replace` met le nouveau fichier à la place de l'ancien **en une
seule opération** (atomique sous Windows et Linux). Jusqu'à l'étape 3 l'ancien fichier est intact, après elle le
nouveau est complet. Et si `users.json` est abîmé quand même, le serveur **refuse de démarrer** avec un message au
lieu de l'écraser. `chats.json` est écrit de la même façon.

### Sessions : ne pas renvoyer le mot de passe à chaque fois

Après la connexion, le serveur donne à la page un **jeton de session** : 32 octets aléatoires (256 bits,
impossible à deviner). La page le garde dans `sessionStorage` et le renvoie après un rafraîchissement ou une coupure
(`resume`), sans redemander le mot de passe.

- `sessionStorage` = **un par onglet** (gardé au rafraîchissement, oublié à la fermeture de l'onglet). L'original
  utilisait `localStorage`, **partagé par tous les onglets** : connecté en `bob` dans l'onglet 2, l'onglet 1
  devenait `bob` en se rafraîchissant (le « refresh pb » du TODO).
- « Log out » **révoque** le jeton sur le serveur : même copié, il ne sert plus à rien (dans l'original, il restait
  valable pour toujours).
- Les jetons sont en mémoire : redémarrer le serveur déconnecte tout le monde, et la page explique qu'il faut se
  reconnecter.

### Les attaques, et ce qui reste

| Attaque | Ce qui protège ici | Ce qui reste (limite) |
|---|---|---|
| Vol de `users.json` puis essais hors ligne | sel + PBKDF2 600 000 tours | un mot de passe très courant (`azerty12`) sera quand même trouvé : PBKDF2 ralentit, il ne remplace pas un bon mot de passe |
| Essais en ligne sur la page de connexion | ≈ 0,5 s de calcul par essai | pas de blocage après N échecs (à ajouter dans un vrai service) |
| Écoute du réseau | messages chiffrés dans la page | le mot de passe et le jeton passent sur `ws://`, **non chiffré** : en vrai il faut `wss://` (TLS) |
| Savoir si un compte existe | même réponse « Wrong username or password. » pour un nom inconnu et un mauvais mot de passe | l'inscription dit forcément « already taken » ; et un nom inconnu répond tout de suite, un mauvais mot de passe après 0,5 s |
| Vol du jeton par du JavaScript injecté (XSS) | `textContent` partout : aucun nom, bio ou message n'est interprété comme du HTML | le jeton n'expire pas tant que le serveur tourne |
| Se faire passer pour quelqu'un | le serveur met lui-même l'expéditeur (`sender`) | le **nom d'affichage** est libre (Bob peut s'appeler « Alice ») : la page affiche toujours le **@username** à côté. Des lettres qui se ressemblent (`а` cyrillique / `a` latin) donnent deux noms différents |

Pourquoi ne pas hacher le mot de passe dans la page ? Le hash deviendrait le nouveau mot de passe : celui qui
l'intercepte s'en sert directement. La bonne réponse est `wss://` et un hachage lent **côté serveur**.

### Ce que voit le serveur

Les messages : seulement `target`, `cipher`, `ciphertext` (il n'y a plus d'option « sans chiffrement » et le
serveur refuse tout autre nom de chiffrement). `chats.json` ne contient que du chiffré. Le serveur **affiche tout ce
qu'il reçoit, sauf le mot de passe**, remplacé par `***` :

```
10:24:11 < from guest: {"type": "login", "username": "alice", "password": "***"}
10:24:18 < from alice: {"type": "message", "target": "bob", "cipher": "vigenere", "ciphertext": "CEXCBYG L P'CFFG"}
```

## 2. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 serveur + deux fenêtres, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Il faut **Python 3.9+**. Au premier lancement, le lanceur crée `.venv` et installe `websockets`. Le serveur
démarre avec un **`users.json` vide** (créé s'il n'existe pas), puis, **dès que le port 8766 répond**, ouvre deux
fenêtres de chat (`server_v5.py --open`). La fenêtre du serveur montre tout ce qu'il reçoit ; **Ctrl+C** l'arrête.

Essai conseillé : créez `alice` dans une fenêtre et `bob` dans l'autre, connectez-vous, écrivez à « Everyone » puis
en privé, rafraîchissez une fenêtre (on reste connecté), regardez `users.json`.

`users.json` et `chats.json` sont dans `.gitignore` : de vrais comptes ne doivent jamais aller dans git (les
fichiers de l'ancien dépôt, qui contenaient de vrais comptes, n'ont pas été copiés).

## 3. Tester

`run_tests.bat` / `./run_tests.sh` installent `pytest` dans `.venv` puis lancent :

- `tests/test_accounts.py` (**32 tests**) : réglages réels (PBKDF2-SHA256, sel de 16 octets, ≥ 200 000 tours,
  valeur recalculée avec `hashlib`), un essai prend du temps, même mot de passe → empreintes différentes, le mot de
  passe n'apparaît jamais, `compare_digest` utilisé pour les deux formats, ancien compte SHA-256 vérifié puis
  converti, 5 bons et 11 mauvais noms d'utilisateur (vide, espaces, HTML, caractère invisible, majuscules…), règles
  du mot de passe, recherche d'un nom ; écriture de fichier : **disque plein au milieu de l'écriture** et
  **remplacement final impossible** → l'ancien `users.json` intact, aucun fichier temporaire oublié ; fichier abîmé
  refusé et jamais écrasé.
- `tests/test_server.py` (**35 tests**, vrai serveur sur un port libre, `users.json` temporaire) : inscription puis
  connexion, mauvais mot de passe = nom inconnu, nom déjà pris (même par **deux inscriptions simultanées**),
  inscriptions refusées, **aucun mot de passe dans le journal ni dans `users.json`**, ancien compte converti à la
  connexion, jeton après rafraîchissement et révoqué par la déconnexion, deux onglets du même compte, message global
  (champs ajoutés par un client jetés, seul le chiffré gardé), message privé reçu par les deux seulement, messages
  refusés (dont `cipher: "none"`), historique séparé par conversation et conservé après redémarrage, profil vérifié,
  trames invalides, trame énorme, client qui disparaît en plein envoi, `users.json` abîmé, port pris, premier
  démarrage, journal avec de l'arabe dans une console cp1252.
- `tests/relay.test.js` (13 tests, `node --test`) : trames, mêmes règles de nom et de mot de passe que le serveur,
  trames reçues (un vieux message de l'original dans l'historique est ignoré), reconnexion.
- `tests/suite.test.js` (19) et `tests/ciphers.test.js` (15) : les quatre chiffrements, mêmes tests qu'au TP06.
- **Résultat : 114 tests réussis** (67 pytest + 47 node). Sabotages volontaires : 14 essayés, 14 détectés (1 000
  tours au lieu de 600 000, sel fixe, `==` au lieu de `compare_digest`, pas de conversion des anciens comptes,
  écriture directe dans `users.json`, fichier abîmé écrasé, nom en double accepté, mauvais mot de passe accepté,
  mot de passe dans le journal, pas de deuxième vérification du nom, jeton non révoqué, texte en clair accepté,
  message privé envoyé à tous).
- Testé aussi dans Chrome (Playwright) avec le vrai serveur : 45 vérifications (inscription avec erreurs expliquées,
  connexion, messages globaux et privés, pastille de non-lus, une 3ᵉ personne ne reçoit pas les messages privés,
  rafraîchissement des deux onglets, profil, XSS, ancien compte SHA-256 connecté depuis la page puis converti,
  `users.json` / `chats.json` / journal sans mot de passe ni texte clair, déconnexion, redémarrage du serveur, 375 px).

## 4. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP08: original version"> tp08 -- 08-messenger-v5-auth`.

| Problème trouvé dans l'original | Correction |
|---|---|
| **Un seul SHA-256** par mot de passe (≈ 440 000 essais/s sur un cœur), comparé avec `==` | PBKDF2-HMAC-SHA256, 600 000 tours, sel aléatoire de 16 octets par compte, `hmac.compare_digest` ; anciens comptes acceptés et convertis à la connexion |
| **`users.json` écrit directement** : après un fichier à moitié écrit, le serveur repartait de zéro et la première inscription **effaçait tous les comptes** (vérifié) | écriture atomique (fichier temporaire + `fsync` + `os.replace`) ; un fichier abîmé arrête le serveur, sans l'écraser |
| **Impossible de s'inscrire depuis la page** : pas de formulaire d'inscription (`register()` lisait `reg-username`, qui n'existait pas), seulement un lien « Have an account? Login » | « Log in » / « Create an account », règles affichées, mot de passe à taper deux fois, option « Show the password » |
| **Page cassée** : en-tête et corps collés trois fois (3 `#auth-screen`, 2 `#app-container`), CSS affiché comme du texte, et **après la connexion l'écran restait vide** (aucun contrôle du chat visible) | page réécrite avec le thème commun, étiquettes, 375 px |
| **Vigenère, Substitution, Transposition envoyaient le texte en clair** (Vigenère + clé `CLE` → trame `"encrypted":"secret plan"`), option par défaut « No Encryption » : **messages en clair dans `chats.json`** (vérifié) | les quatre vrais chiffrements (modules du TP06), plus d'option « sans chiffrement », le serveur refuse tout autre nom |
| **`localStorage` partagé par les onglets** : l'onglet d'alice devenait bob au rafraîchissement, un 2ᵉ onglet s'ouvrait déjà connecté, une 2ᵉ connexion du même compte invalidait le jeton de la 1ʳᵉ | jeton dans `sessionStorage` (un par onglet), plusieurs jetons par compte |
| **« Logout » ne révoquait rien** : le jeton marchait encore après (vérifié), et pour toujours | `logout` révoque le jeton sur le serveur |
| Noms acceptés : `" "`, `"a b"`, `42`, 5 000 caractères, `<img src=x onerror=…>`, et `alice` **et** `Alice` ; mot de passe `1` accepté | 3–20 lettres / chiffres / `_ - .`, unique sans tenir compte des majuscules, même en cas d'inscriptions simultanées ; 8 caractères au moins |
| **XSS** : noms, bios et messages insérés avec `innerHTML` (vérifié : `document.title` changé par un nom d'utilisateur et par un message), nom glissé dans `onclick="selectChat('…')"` | `textContent` partout ; aucun HTML construit avec du texte reçu |
| Profil : champs quelconques, nom d'affichage vide (`display_name[0]` plantait les autres pages), couleur `red;background:url(http://evil)` insérée dans `style`, bio de 3 000 caractères ; profil qui n'est pas un objet → exception | nom d'affichage 1–30, bio ≤ 80, couleur `#rrggbb` ; le @username est toujours affiché à côté du nom d'affichage |
| Message : destinataire inexistant, `encrypted` qui est un objet, méthode `rot99` acceptés et enregistrés | destinataire `global` ou compte existant, 4 chiffrements, 10 000 caractères au plus, message reconstruit par le serveur (expéditeur et heure mis par lui) |
| `login` sans mot de passe → exception, **aucune réponse** ; JSON invalide ignoré ; `except Exception` général ; message de plus de 1 Mo coupé sans explication | réponse `error` avec la raison et la demande concernée ; trames limitées à 64 Ko |
| **Plantage au démarrage** dès que la sortie va dans un fichier (`UnicodeEncodeError` sur `ℹ`) | sortie qui ne plante jamais |
| `requirements.txt` = `# websockets>=12` **commenté** : rien n'était installé ; `run.bat` / `run.sh` dépendaient de `../../scripts` | `websockets>=13` ; lanceurs autonomes (`.venv`, attente du port, deux fenêtres, menu de tests, pause en cas d'erreur) |
| Pas de reconnexion : page morte après un redémarrage du serveur, sans rien dire ; `alert()` | reconnexion automatique, état de la connexion affiché, messages dans la page |
| Nom « FALCONIX V5 » (déjà renommé « Alpha Chat V5 » dans le dépôt source) | « Alpha Chat » partout |

## 5. Captures d'écran

Le chat d'alice, conversation privée avec bob (case « Show what the server relays and stores » cochée) : chaque
message en clair avec ses clés et, en dessous, ce que le serveur stocke ; à gauche son profil et les conversations :

![Chat](screenshots/2-chat.png)

L'inscription sur un téléphone (375 px), avec les règles affichées :

![Inscription 375 px](screenshots/1-login-375px.png)

Le chat sur un téléphone (375 px) : le message d'alice qui contient du HTML (`<img … onerror=…>`) reste du texte :

![Chat 375 px](screenshots/3-mobile-375px.png)

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `server_v5.py` | le serveur : comptes, sessions, messages globaux et privés, historique, journal sans mot de passe |
| `accounts.py` | hachage PBKDF2, vérification (ancien et nouveau format), conversion, règles, écriture atomique |
| `client_v5.html` + `style.css` | la page Alpha Chat (thème commun) |
| `relay.js` | côté navigateur : trames, règles de nom / mot de passe, connexion avec reconnexion automatique |
| `caesar.js` / `vigenere.js` / `substitution.js` / `transposition.js` / `suite.js` | les quatre chiffrements (copies du TP06) |
| `tests/` | `test_accounts.py`, `test_server.py` (pytest), `relay.test.js`, `suite.test.js`, `ciphers.test.js` (node) |
| `.gitignore` | `users.json` et `chats.json` (créés au premier démarrage) ne vont jamais dans git |
| `TODO.md` | ce qui a été corrigé, et ce qui reste hors sujet (photo de profil, fichiers) |
| `requirements.txt` / `requirements-dev.txt` / `pytest.ini` | dépendances et réglage de pytest |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** accounts. The server must check passwords **without keeping them**. Each account in `users.json` holds
a random 16-byte salt and **PBKDF2-HMAC-SHA256 with 600,000 iterations** (OWASP 2023; the TP asked for ≥ 200,000),
compared with `hmac.compare_digest`. The salt defeats precomputed tables and identical passwords; the iterations make
an offline attack on a stolen file slow (≈ 0.57 s per guess here, versus ≈ 440,000 guesses/s for the original single
SHA-256); constant-time comparison leaks nothing through timing. **Old SHA-256 accounts still log in** and are
upgraded at that moment (the only time the password is known). `users.json` is written **atomically** (temporary file,
`fsync`, `os.replace`): the original truncated the file first, and after a crash its next registration wiped every
account. A damaged file now stops the server instead of being overwritten. After login a 256-bit session token is kept
per tab in `sessionStorage` (the original's shared `localStorage` swapped users between tabs) and revoked by logout.
Passwords never appear in the log (`***`) or on disk; messages stay end-to-end encrypted (no plaintext option, the
server refuses unknown ciphers, `chats.json` holds ciphertext only). Remaining limits: `ws://` is not encrypted (use
`wss://`), no lockout after failed logins, registration reveals taken names, display names can imitate someone (the
`@username` is always shown).

**Run:** `run.bat` / `./run.sh` (starts with an empty `users.json`). **Test:** `run_tests.bat` / `./run_tests.sh`:
67 pytest + 47 `node --test` (114 total, 14/14 mutations caught), plus 45 Playwright checks against the real server.

**Fixed vs. the original:** fast SHA-256 and `==`; non-atomic writes losing all accounts; no registration form at
all; a page pasted three times that showed an empty screen after login; three "ciphers" that sent plaintext (stored in
`chats.json`), "No Encryption" by default; shared `localStorage` sessions; logout that revoked nothing; no username or
password rules (case duplicates, HTML, 5,000 chars, password `1`); XSS; unchecked profiles (CSS injection, crashing
empty names); unchecked messages; silent errors; startup crash with redirected output; a commented-out requirement;
no reconnection; launchers depending on a parent folder; "FALCONIX V5" → "Alpha Chat".
