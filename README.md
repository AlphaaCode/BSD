# BSD — Bio et sécurisation de données

**Université :** USTHB — Master 2
**Module :** Bio et sécurisation de données
**Auteur :** Yazid Bensefia

Ce dépôt contient mes TP, **refaits un par un** : pour chaque TP je garde la version
d'origine, puis je la vérifie, je corrige les erreurs, j'améliore l'interface et j'ajoute des tests.
Le but est de comprendre chaque chiffrement et de pouvoir expliquer chaque ligne de code.

## Les TP

| TP | Sujet | Dossier | Statut |
|----|-------|---------|--------|
| 01 | Chiffre de César (substitution par décalage) | [`01-caesar/`](01-caesar/) | ✅ corrigé, testé |
| 02 | Chiffre de Vigenère : chiffrement + casseur automatique (CryptoBox) | `02-vigenere/` | ✅ corrigé, testé |
| 03 | Suite de chiffrements : César + Vigenère dans un seul outil | [`03-cipher-suite/`](03-cipher-suite/) | ✅ corrigé, testé |
| 04 | Messagerie v1 : deux parties échangent des messages chiffrés (navigateur seul) | [`04-messenger-v1/`](04-messenger-v1/) | ✅ corrigé, testé |
| 05 | Messagerie v2 : relais WebSocket (port 8762) | [`05-messenger-v2-websocket/`](05-messenger-v2-websocket/) | ✅ corrigé, testé |
| 06 | Messagerie v3 : quatre chiffrements (port 8763) | [`06-messenger-v3-4-ciphers/`](06-messenger-v3-4-ciphers/) | ✅ corrigé, testé |
| 07 | Messagerie v4 : chat multi-utilisateurs + espion (port 8764) | [`07-messenger-v4-multiuser/`](07-messenger-v4-multiuser/) | ✅ corrigé, testé |
| 08 | Messagerie v5 : comptes et hachage des mots de passe (port 8766) | [`08-messenger-v5-auth/`](08-messenger-v5-auth/) | ✅ corrigé, testé |

## Comment lancer un TP

Chaque dossier est **autonome** (on peut le télécharger seul) et contient son propre `README.md`.

| | Windows | Linux / macOS |
|---|---|---|
| Lancer le TP | double-clic sur `run.bat` | `./run.sh` |
| Lancer les tests | double-clic sur `run_tests.bat` | `./run_tests.sh` |

Prérequis : **Python 3.9+** (le lanceur crée un environnement `.venv` et installe les paquets tout seul)
et **Node.js 18+** (uniquement pour les tests JavaScript).

## Voir le travail de correction (avant / après)

Chaque TP a deux commits : `TPxx: original version` (le code tel que rendu au départ) puis
`TPxx: fixes, improved UI, tests`. Pour comparer :

```
git log --oneline -- 01-caesar
git diff <commit-original> tp01 -- 01-caesar
```

## Organisation

- `assets/style.css` : thème commun (sombre, contrasté). Il est **copié** dans chaque TP (`<TP>/style.css`)
  pour que le TP fonctionne seul.
- `<TP>/screenshots/` : captures d'écran utilisées dans le README du TP.

---

## English summary

University coursework (USTHB, Master 2, module "Bio et sécurisation de données"): eight labs on classical ciphers and a
secure messenger, redone one at a time. Each lab folder is self-contained (`run.bat` / `run.sh` to start,
`run_tests.bat` / `run_tests.sh` to test), with a French README, an English summary, screenshots and tests.
Git history keeps the original version of each lab and the fixed version as separate commits, so the changes
can be reviewed with `git diff`.
