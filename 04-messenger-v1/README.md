# TP04 — Messagerie v1 : deux onglets, une clé partagée (sans serveur)

**Objectif :** une première messagerie « sécurisée » : un **expéditeur** chiffre, le message passe par un
**canal** que tout le monde peut lire, et le **destinataire** déchiffre avec *sa* copie de la clé.

Deux pages, double-clic, sans installation ni serveur : `sender.html` (expéditeur) et `receiver.html`
(destinataire). Le canal est le `localStorage` du navigateur, partagé par les deux onglets.

## 1. Le principe (expliqué simplement)

C'est du **chiffrement symétrique à clé pré-partagée** : l'expéditeur et le destinataire se sont mis d'accord
*à l'avance* sur la clé (par exemple de vive voix). Ensuite :

```
expéditeur                      canal (lisible par tous)                destinataire
"HELLO" --César, clé 3-->   {cipher: "caesar", ciphertext: "KHOOR"}   --César, clé 3--> "HELLO"
```

- Le canal ne contient **que** `time`, `cipher` et `ciphertext` : jamais le texte clair, jamais la clé.
  On peut le vérifier soi-même : F12 → *Application* → *Local Storage* → `tp04-channel`.
- Le nom du chiffrement voyage avec le message : ce n'est pas un secret (**principe de Kerckhoffs** : la
  sécurité ne doit reposer que sur la clé, pas sur le fait de cacher l'algorithme).
- Le destinataire tape sa clé ; s'il se trompe de clé, il obtient du charabia (capture 3). Avec `CLEF` au lieu
  de `CLE`, les 3 premières lettres sont justes puis tout devient faux : on voit que chaque lettre de la clé
  agit sur une position.
- Les chiffrements sont ceux des TP précédents (`caesar.js`, `vigenere.js`, `suite.js` : mêmes fichiers que le TP03).

### Ce que voit un espion, et les limites

- Quelqu'un qui lit le canal voit le chiffré, le chiffrement utilisé et l'heure (les **métadonnées**), mais pas
  le contenu… tant que le chiffrement tient : un César se casse en 25 essais, un Vigenère par Kasiski / IC (TP02).
- Le point faible est la **distribution de la clé** : il faut se rencontrer avant pour l'échanger. C'est le
  problème que la cryptographie à clé publique (Diffie-Hellman, RSA) résoudra plus tard.
- `localStorage` n'est pas un vrai réseau : il ne marche qu'entre onglets du **même navigateur** sur le même
  ordinateur (le TP05 passera à un vrai serveur WebSocket).

## 2. Lancer

| | Windows | Linux / macOS |
|---|---|---|
| Menu (1 ouvrir l'expéditeur et le destinataire, 2 tests) | double-clic sur `run.bat` | `./run.sh` |
| Tests seulement | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Les deux onglets doivent être dans le **même navigateur**, de préférence **Chrome, Edge, Opera ou Brave**.
**Firefox** donne à chaque fichier ouvert en double-clic son propre `localStorage` : les deux pages ne se voient
pas (c'est une protection de Firefox, pas une erreur du TP).

Écrire un message dans l'expéditeur : l'aperçu montre en direct ce qui sera écrit dans le canal.
**Entrée** envoie, **Maj+Entrée** fait un retour à la ligne. Le destinataire se met à jour tout seul.

## 3. Tester

`run_tests.bat` / `./run_tests.sh` lancent `node --test` (**Node.js 18+**, rien à installer). Pas de Python ici :
tout se passe dans le navigateur.

- `tests/channel.test.js` (14 tests) : le trajet complet expéditeur → canal → destinataire, le canal ne contient
  ni texte clair ni clé, mauvaise clé = charabia, ordre des messages, HTML gardé comme texte, accents et arabe,
  canal vide / cassé / ancien format, canal plein (quota), message trop long, `localStorage` bloqué.
- `tests/suite.test.js` (19 tests) : les chiffrements (mêmes tests que le TP03), dont `HELLO` + 3 = `KHOOR` et
  `ATTAQUE A L'AUBE` + `CLE` = `CEXCBYG L P'CFFG`.
- **Résultat : 33 tests réussis.** Sabotages volontaires de `channel.js` : 7 essayés, 7 détectés (ordre inversé,
  entrées invalides acceptées, clé ajoutée au message, message d'erreur brut…).
- Les deux pages ont aussi été testées ensemble dans Chrome (Playwright, deux vrais onglets) : 32 vérifications
  (mise à jour en direct, Entrée / Maj+Entrée, XSS, quota plein, canal corrompu, 375 px, aucune requête externe).

## 4. Ce que j'ai corrigé par rapport à la version d'origine

L'historique git garde l'original : `git diff <commit "TP04: original version"> tp04 -- 04-messenger-v1`.

| Problème trouvé dans l'original | Correction |
|---|---|
| **Le canal contenait le texte clair et la clé** : `{"original":"HELLO","encrypted":"KHOOR","key":"3"}`. N'importe qui lisant le `localStorage` lisait tout | le canal ne contient que `time`, `cipher`, `ciphertext` (test dédié) |
| **Le destinataire ne demandait aucune clé** : il prenait celle stockée dans le canal | le destinataire tape sa propre clé ; mauvaise clé = charabia |
| `messenger_single_page.html` : le « destinataire » affichait le texte d'origine (`decryptedText: message // Same as original for demonstration`) sans rien déchiffrer, avec un faux statut « 🟢 Connected » | page supprimée : elle trompait sur ce qui se passe. Il reste une seule version : les deux vraies pages |
| **XSS** : le message était inséré avec `innerHTML` ; `<img src=x onerror=...>` exécutait du code dans les deux pages | tout est affiché avec `textContent` (test Playwright) |
| Message trop gros (6 Mo) : erreur de quota non gérée, mais l'expéditeur affichait quand même « Sent to Server » ; la page se figeait | limite de 10 000 caractères, quota plein → message clair, rien n'est affiché comme envoyé si ce n'est pas dans le canal |
| Canal corrompu (`{oops`) : le destinataire plantait toutes les 3 secondes | lecture robuste : entrées invalides ignorées et signalées, bouton « Clear the channel » |
| Destinataire : relecture toutes les 3 s (`setInterval`) et reconstruction complète | événement `storage` du navigateur : mise à jour immédiate, sans boucle |
| `alert()` à chaque envoi et à chaque erreur (bloque la page) | messages dans la page, sous le champ concerné |
| César : clés 0, 26, −3 refusées ; `3.5` lu comme 3 et `1e1` comme 1 | règles du TP01 (toute clé entière, lecture stricte) |
| Vigenère : `à`, `é` non chiffrés (`Attaque à l'aube` → `Cexcbyg à w'ewmi`) ; la clé `clé` refusée | règles du TP02 : `CEXCBYG L P'CFFG`, `clé` = `CLE` |
| Message rogné (`trim()`) | message envoyé tel quel (un message vide ou blanc n'est pas envoyé) |
| Page unique : polices Google (requêtes externes) | polices du système, icônes intégrées |
| `run.sh` dépendait de `../../scripts/common.sh` | lanceurs autonomes, menu avec les tests |

## 5. Captures d'écran

L'expéditeur : clé, aperçu de ce qui part dans le canal, messages envoyés depuis cet onglet :

![Expéditeur](screenshots/1-sender.png)

Le destinataire : ce que tout le monde peut lire, et ce que donne *sa* clé :

![Destinataire](screenshots/2-receiver.png)

Le même canal avec une mauvaise clé Vigenère (`CLEF`) : charabia :

![Mauvaise clé](screenshots/3-receiver-wrong-key.png)

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `sender.html` / `receiver.html` + `style.css` | les deux pages (thème commun copié de `assets/style.css`) |
| `channel.js` | le canal : ce qui est écrit dans `localStorage`, lecture robuste, limites |
| `caesar.js` / `vigenere.js` / `suite.js` | les chiffrements, copies du TP03 (eux-mêmes copies des TP01 / TP02) |
| `tests/` | `channel.test.js`, `suite.test.js` |
| `run.bat` `run.sh` `run_tests.bat` `run_tests.sh` | lanceurs |

---

## English summary

**Goal:** a first "secure messenger" with a pre-shared key and no server: `sender.html` encrypts (Caesar or
Vigenère) and writes to a channel (the browser's `localStorage`), `receiver.html` reads the channel and decrypts
with its own copy of the key. The channel holds only `{time, cipher, ciphertext}`; the cipher name is public
(Kerckhoffs). Limits: metadata is visible, the ciphers are weak, and the key must be exchanged in advance.

**Run:** `run.bat` / `./run.sh` opens both pages (same browser: Chrome/Edge/Opera; Firefox isolates `file://` pages).
**Test:** `run_tests.bat` / `./run_tests.sh` (33 `node --test` tests, mutation-checked).

**Fixed vs. the original:** the channel stored the plaintext and the key, the receiver used the key from the channel,
the single-page version faked decryption (removed), XSS through `innerHTML`, quota errors reported as "sent",
a corrupted channel crashed the receiver, polling replaced by the `storage` event, `alert()` popups, Caesar/Vigenère
key and accent bugs (TP01/TP02 rules), trimmed messages, external fonts, launcher depending on a parent folder.
