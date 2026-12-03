# TP07 — Messagerie v4 : chat de groupe + espion (port 8764)

**Objectif :** passer de « un expéditeur → un destinataire » (TP05, TP06) à un **salon** où chacun parle à tout
le monde, et montrer ce que voit un **espion passif** branché sur le même serveur.

- `ultimate_server.py` : le relais de groupe, sur **ws://localhost:8764**.
- `ultimate_messenger.html` : la page de chat (à ouvrir dans deux onglets = deux personnes).
- `hacker_bot.html` : l'espion. Il ne fait qu'écouter et essaie de lire les messages **sans avoir les clés**.

## 1. Le principe (expliqué simplement)

### Le relais de groupe

1. Chaque page se connecte ; le serveur lui donne un nom provisoire (`User1`, `User2`…). On peut choisir son nom :
   20 caractères au plus, pas de caractères invisibles, et **pas deux personnes connectées avec le même nom**
   (`Alice` et `alice` comptent comme le même nom).
2. La page chiffre le message **avant** de l'envoyer et n'envoie que `{"type":"message","cipher":...,"ciphertext":...}`.
3. Le serveur y ajoute lui-même le **nom de l'expéditeur** et l'**heure**, puis l'envoie à **tout le monde, y compris
   l'expéditeur**. La page n'affiche donc son propre message que quand le serveur l'a vraiment reçu.
4. Chaque page déchiffre avec **ses propres clés**, une par chiffrement. Si on change une clé, toute la
   conversation est re-déchiffrée : on voit tout de suite ce qu'obtient quelqu'un qui n'a pas la bonne clé.

| Trame | Sens | Contenu |
|---|---|---|
| `message` | page → serveur | `cipher`, `ciphertext` (jamais le texte clair, jamais la clé) |
| `message` | serveur → tous | la même chose + `sender` et `time`, ajoutés par le serveur |
| `name` / `welcome` | page ↔ serveur | demande d'un nom / nom accordé |
| `system` | serveur → tous | « Alice joined the chat », « Bob left the chat »… + la liste des connectés |
| `typing` | page → serveur → les autres | « Alice est en train d'écrire » : **aucun texte**, au plus une trame toutes les 2 s |
| `error` | serveur → une page | pourquoi une demande est refusée (`about` = `name`, `message` ou `frame`) |

Il n'y a **pas de mot de passe** : n'importe qui peut prendre un nom libre. C'est le sujet du TP08.

### L'espion : une écoute passive

**Qui peut écouter ?** Quelqu'un sur le même Wi-Fi (`ws://` n'est pas chiffré), l'administrateur du serveur, ou
tout simplement **un autre client du relais**. C'est ce que fait `hacker_bot.html` : pour le serveur, c'est une
page de chat qui ne parle jamais (elle apparaît comme un `UserN` muet dans la liste). Elle reçoit **exactement**
les mêmes trames que les autres.

**Ce qu'il apprend sans rien casser (les métadonnées) :** les noms, qui est connecté, qui arrive et qui part,
qui écrit et à quel moment, l'heure de chaque message, sa longueur et le chiffrement utilisé. Le chiffrement cache
le **contenu**, pas tout ça.

**Ce qu'il fait avec le chiffré (`attack.js`) :**

| Chiffrement | Attaque | Résultat sur un message de chat |
|---|---|---|
| **César** | seulement 26 clés : il les **essaie toutes** (force brute) et garde le texte qui ressemble le plus à du français ou de l'anglais | **lu**. Sur 20 messages courts × 4 clés, la bonne clé arrive en tête 80 fois sur 80 (l'original : 4 sur 10) |
| **Vigenère** | il faut d'abord la longueur de la clé (Kasiski, indice de coïncidence : TP02), donc un **long** texte | pas cassé. Mais si on garde la même clé, l'espion accumule les messages… |
| **Substitution** | 26! ≈ 4 × 10²⁶ clés, impossible de tout essayer ; l'**analyse de fréquences** marche sur un long texte | pas cassé ; la page montre les lettres les plus fréquentes (sans doute E, A, S…) |
| **Transposition** | aucune lettre n'est changée, elles sont seulement déplacées | l'espion connaît **toutes les lettres** du message : un message court est une anagramme facile |

Comment il reconnaît le bon texte parmi les 26 essais de César :

```
score = 2 × (lettres qui forment des mots connus : le, de, oui, merci, demain, the, you…)
      +     moyenne de log(fréquence en français) de chaque lettre
```

- Les **mots connus** comptent le plus : un message court (« ok merci ») a trop peu de lettres pour que les
  fréquences suffisent. Les mots d'une lettre (`a`, `y`) ne comptent pas : une mauvaise clé en produit trop facilement.
- Les **fréquences** départagent les textes sans mot connu : E (14,7 %) donne log ≈ −1,9, W (0,05 %) donne log ≈ −7,6.
  Avec le logarithme, un W rare ne peut pas être compensé par quelques E.
- La page dit honnêtement si c'est **« likely »** (les mots connus couvrent au moins la moitié des lettres) ou
  seulement **« only a guess »** (prénoms, abréviations…). L'original affichait toujours « SUCCESS ».

**Ce qu'il ne peut pas apprendre :** les **clés** (elles ne passent jamais par le serveur) et, ici, le contenu des
messages courts chiffrés en Vigenère, substitution ou transposition.

**Preuve :** pendant le test dans Chrome, toutes les trames reçues par l'espion ont été enregistrées : chaque
message n'a que 5 champs (`type`, `cipher`, `ciphertext`, `sender`, `time`). Ni texte clair (« Salut Bob »,
« ATTAQUE », « secret draft » tapé dans la zone de texte…), ni clé (`PHQGIUMEAY…`, `ZEBRAS`). Le journal du serveur,
qui affiche **tout ce qu'il reçoit**, montre la même chose.

**La leçon :** chiffrer dans la page (de bout en bout) empêche le serveur et l'espion de lire… **si le chiffrement
est solide**. César ne protège rien ; les autres tiennent ici seulement parce que les messages sont courts.
Aujourd'hui on utilise AES (ou un vrai chiffrement de bout en bout) et `wss://` (TLS) contre l'écoute sur le
réseau ; les métadonnées restent visibles par le serveur dans tous les cas.

## 2. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 serveur + deux chats + l'espion, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Il faut **Python 3.9+**. Au premier lancement, le lanceur crée `.venv` et installe `websockets`. Le serveur
démarre et, **dès que le port 8764 répond**, ouvre deux pages de chat et l'espion (`ultimate_server.py --open`).
La fenêtre du serveur montre tout ce qu'il reçoit ; **Ctrl+C** l'arrête.

Essai conseillé : nommez les deux onglets `Alice` et `Bob`, envoyez un message avec chaque chiffrement et regardez
l'espion. Clés par défaut (les mêmes partout) : César `3`, Vigenère `CLE`, Substitution
`PHQGIUMEAYLNOFDXJKRCVSTZWB`, Transposition `ZEBRAS`.

## 3. Tester

`run_tests.bat` / `./run_tests.sh` installent `pytest` dans `.venv` puis lancent :

- `tests/test_server.py` (**30 tests pytest**, vrai serveur sur un port libre, vrais clients) : message reçu par
  tous (expéditeur et espion compris) ; un faux `sender`, une fausse heure ou des champs `plaintext` / `key` ajoutés
  par un client sont **jetés** ; le journal ne contient que le chiffré ; les 4 chiffrements et l'arabe ; arrivée,
  changement de nom et départ annoncés avec la liste ; 9 noms refusés (vide, trop long, invisible, doublon,
  pas du texte…) ; un nom en HTML reste du texte ; `typing` envoyé aux autres seulement, sans texte ; 7 trames
  invalides avec un message d'erreur clair ; message énorme (plus de 64 Ko) : seul ce client est coupé ; client qui disparaît
  en plein envoi ; port déjà pris ; `--open` ouvre les trois pages ; journal avec de l'arabe dans une console cp1252.
- `tests/attack.test.js` (9 tests) : force brute de César sur 20 messages courts français / anglais × 4 clés (la
  bonne en tête à chaque fois), 26 clés essayées, mots connus, fréquences, verdict honnête, analyse des 3 autres
  chiffrements (aucun texte clair n'apparaît).
- `tests/relay.test.js` (10 tests) : trames envoyées (le message n'a que `cipher` et `ciphertext`, `typing` n'a
  pas de texte), trames reçues (tout ce qui est inattendu est ignoré), reconnexion automatique (faux réseau).
- `tests/suite.test.js` (19) et `tests/ciphers.test.js` (15) : les quatre chiffrements, mêmes tests qu'au TP06.
- **Résultat : 83 tests réussis.** Sabotages volontaires : 13 essayés, 13 détectés (score sans les mots connus,
  sans les fréquences ou sans le log, tri inversé, verdict toujours « likely », 25 clés au lieu de 26, nom invisible
  ou en double accepté, limites de taille enlevées, chiffrement inconnu accepté, champs du client relayés…).
- Testé aussi dans Chrome (Playwright) avec le vrai serveur, deux chats et l'espion : 37 vérifications (noms, les
  quatre chiffrements de bout en bout, clé changée, indicateur d'écriture, XSS, trames capturées côté espion,
  journal du serveur, redémarrage du serveur : les trois pages se reconnectent et reprennent leur nom, 375 px).

## 4. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP07: original version"> tp07 -- 07-messenger-v4-multiuser`.

| Problème trouvé dans l'original | Correction |
|---|---|
| Le serveur **relayait tels quels tous les champs reçus** : un client qui ajoutait `original` ou `key` les envoyait à tout le monde, espion compris ; une trame `typing` avec du HTML en plus était relayée aussi | le serveur reconstruit chaque trame avec les seuls champs prévus (testé) |
| **Pas de champ pour le nom** : on était `User1`, `User2`… et le nom changeait à chaque reconnexion. Côté serveur, aucun contrôle : nom vide, `<img src=x onerror=…>`, 5 000 caractères, `null`, `42`, et deux personnes avec le même nom | champ « Your name » renvoyé automatiquement après une reconnexion ; `check_name` : 1 à 20 caractères imprimables, unique sans tenir compte des majuscules, message clair sinon |
| **XSS** : messages et noms insérés avec `innerHTML` (vérifié : `document.title` changé en « XSS » dans les deux onglets de chat ; l'espion utilisait aussi `innerHTML`) | `textContent` partout (testé avec un message et un nom en HTML) |
| **Une seule clé pour les quatre chiffrements** : Bob réglé sur Vigenère/`CLE` qui recevait un message César voyait un texte vide, jamais re-déchiffré | une clé par chiffrement ; chaque message est déchiffré avec la clé de *son* chiffrement, et tout est re-déchiffré quand une clé change |
| **L'espion devinait mal** : mots anglais seulement, 4 messages sur 10 retrouvés, toujours « SUCCESS » avec une « confiance » sans signification (`ok merci` → `so qivgm` ; `rendez-vous demain matin` → « clé 0 », c'est-à-dire le chiffré lui-même) ; faux délai de 50 ms ; César seulement | `attack.js` : mots français + anglais et fréquences du français (80/80), verdict honnête, et pour les trois autres chiffrements ce que l'espion apprend vraiment |
| L'espion **ne se reconnectait pas** après un redémarrage du serveur (« RETRYING… » pour toujours) | même connexion que les pages (`relay.js`), reconnexion testée |
| Une trame `typing` **à chaque touche** (30 touches → 30 trames chez l'espion) | au plus une toutes les 2 s, sans texte |
| Trames invalides ignorées sans rien dire ; message de 2 Mo : connexion coupée sans explication | réponse `error` avec la raison ; limite de 10 000 caractères vérifiée dans la page avant l'envoi |
| Serveur : **plantage au démarrage** dès que la sortie va dans un fichier (`UnicodeEncodeError` sur l'émoji 🔐), `except Exception` général, `asyncio.gather`, la doc annonçait le port 8765 au lieu de 8764 | sortie qui ne plante jamais, erreurs précises, `broadcast()`, port 8764 partout |
| Chiffrements : mêmes défauts qu'au TP06 (accents non chiffrés, transposition qui supprime les espaces et les `_`, clé de substitution non vérifiée, `parseInt` pour César) | modules corrigés du TP06 (`caesar.js`, `vigenere.js`, `substitution.js`, `transposition.js`, `suite.js`) |
| Message rogné (`trim()`), variable globale `event` utilisée dans `setView` | texte envoyé tel quel ; plus de variable globale implicite |
| `run.bat` / `run.sh` dépendaient de `../../scripts` | lanceurs autonomes (`.venv`, attente du port, deux chats + l'espion, menu de tests, pause en cas d'erreur) |

## 5. Captures d'écran

Le chat vu par Alice (case « Show what the server relays » cochée) : ses messages à droite, ceux de Bob à
gauche, en clair avec ses clés et, en dessous, le chiffré que le serveur a relayé ; « Bob is typing… » :

![Chat](screenshots/1-chat.png)

L'espion au même moment : les métadonnées (qui est là, qui écrit), puis chaque message intercepté. Les deux
messages César sont lus (« likely »), Vigenère et substitution résistent, la transposition donne ses lettres :

![Espion](screenshots/2-spy.png)

Sur un téléphone (375 px) :

![Mobile 375 px](screenshots/3-mobile-375px.png)

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `ultimate_server.py` | le relais de groupe : noms, validation, relais à tous, journal de tout ce qu'il reçoit |
| `ultimate_messenger.html` + `style.css` | la page de chat (thème commun) |
| `hacker_bot.html` | l'espion : écoute seulement, affiche métadonnées et analyses |
| `attack.js` | ce que l'espion fait du chiffré : force brute de César, fréquences, anagramme |
| `relay.js` | côté navigateur : trames, connexion avec reconnexion automatique |
| `caesar.js` / `vigenere.js` / `substitution.js` / `transposition.js` / `suite.js` | les quatre chiffrements (copies du TP06) |
| `tests/` | `test_server.py` (pytest), `attack.test.js`, `relay.test.js`, `suite.test.js`, `ciphers.test.js` (node) |
| `requirements.txt` / `requirements-dev.txt` / `pytest.ini` | dépendances et réglage de pytest |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** turn the one-to-one messenger into a **group chat** and show what a **passive eavesdropper** gets. The
relay (`ws://localhost:8764`) gives each page a name (chosen, unique, validated), rebuilds every message from
`cipher` + `ciphertext` only, adds the sender and time itself, and sends it to everyone, including the sender and
`hacker_bot.html`. To the server, the spy is just a client that never talks.

**What the spy learns:** all metadata (names, who is online, who types and when, length, cipher), never the keys.
**Caesar is broken by brute force**: 26 keys, ranked by `2 × letters in known French/English words + mean
log French letter frequency` (right key first in 80/80 short messages; the original found 4/10). Vigenère and
substitution resist on short messages (they need long texts: Kasiski/IC, frequency analysis); a transposition
reveals every letter (anagram). Proof: every frame the spy received was captured in Chrome; only the five
expected fields, no plaintext, no key; the server log shows the same.

**Run:** `run.bat` / `./run.sh`. **Test:** `run_tests.bat` / `./run_tests.sh`: 30 pytest + 53 `node --test` (83
total, 13/13 mutations caught), plus 37 Playwright checks against the real server.

**Fixed vs. the original:** the server relayed any extra field (e.g. a key) to everyone; no name field and no name
validation (empty, HTML, 5000 chars, duplicates); XSS through `innerHTML`; one key shared by four ciphers (messages
shown empty, never re-decrypted); an English-only Caesar cracker that was right 4/10 times yet always said
"SUCCESS"; the spy never reconnected; one typing frame per keystroke; silent errors; startup crash with redirected
output; the TP06 cipher bugs; `trim()`; launchers depending on a parent folder.
