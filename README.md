# BDE-Vote

Application web de gestion des élections du Bureau des Étudiants du Dakar Institute of Technology :
candidatures, campagne, vote en ligne et publication des résultats.

**Technologies :** Python 3.12, Django 5.2, PostgreSQL (Neon), Bootstrap 5. Le site n'utilise pas de JavaScript.

## Sommaire

1. [Installation](#installation)
2. [Les trois espaces](#les-trois-espaces)
3. [Déroulement d'une élection](#déroulement-dune-élection)
4. [Pages du site](#pages-du-site)
5. [Structure du projet](#structure-du-projet)
6. [Sécurité](#sécurité)
7. [Tests](#tests)
8. [Équipe et branches](#équipe-et-branches)
9. [Règles de travail](#règles-de-travail)

## Installation

Il faut Python, Git et une connexion Internet, car la base de données est en ligne.

**1. Récupérer le projet**

```bash
git clone https://github.com/DarkCripteur/Projet_BDE.git
cd Projet_BDE
git checkout develop
```

**2. Créer et activer l'environnement**

```bash
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # Mac ou Linux
```

**3. Installer les dépendances**

```bash
pip install -r requirements.txt
```

**4. Préparer la configuration**

Copier `.env.example` en `.env`, puis renseigner :

| Variable | Rôle |
|---|---|
| `SECRET_KEY` | Clé secrète de Django |
| `DATABASE_URL` | Adresse de la base Neon, à demander à Fustel en privé |
| `EMAIL_URL`, `DEFAULT_FROM_EMAIL` | Facultatif : envoi réel des e-mails |

Sans réglage d'e-mail, le lien « mot de passe oublié » s'affiche dans le terminal.

**5. Lancer le site**

```bash
python manage.py runserver
```

Le site s'ouvre sur http://127.0.0.1:8000.

> La base est commune au groupe : les tables et le compte administrateur existent déjà.
> Il ne faut donc pas lancer `migrate`.

## Les trois espaces

| Rôle | Espace | Ce qu'il y fait |
|---|---|---|
| Administrateur | `/admin/` | Élections, étudiants, directeurs, validation des listes, dépouillement |
| Directeur de campagne | `/campagnes/tableau-de-bord/` | Fiche de sa liste, membres, programme, soumission, suivi |
| Étudiant | `/elections/` | Listes, programmes, vote, résultats |

La connexion est la même pour tous : `/comptes/connexion/`, avec le matricule (ou l'identifiant) ou l'e-mail.
Chacun arrive ensuite dans son espace. Sans le bon rôle, les espaces administrateur et directeur répondent 404.

## Déroulement d'une élection

1. **Préparation :** l'administrateur crée l'élection, importe les étudiants (CSV ou Excel) et crée les directeurs.
2. **Campagne :** il crée une liste candidate pour chaque directeur, puis lance la campagne.
3. **Dossiers :** le directeur complète et soumet son dossier. L'administrateur le valide, le refuse ou demande une correction.
4. **Vote :** l'administrateur ouvre le vote. Le calendrier, les listes et les programmes sont alors figés.
5. **Bulletin :** chaque étudiant inscrit vote une seule fois. Le bulletin n'est relié à personne.
6. **Résultats :** après la clôture, l'administrateur vérifie le dépouillement, l'exporte en PDF ou Excel et publie les résultats.

## Pages du site

| Adresse | Accès |
|---|---|
| `/`, `/a-propos/`, `/nos-missions/` | Tous |
| `/comptes/connexion/`, `/comptes/mot-de-passe/oublie/` | Tous |
| `/resultats/`, `/resultats/<id>/` | Tous, aucun chiffre avant la publication |
| `/mon-espace/`, `/comptes/profil/` | Connectés |
| `/campagnes/` | Connectés, listes validées seulement |
| `/elections/`, `/vote/` | Étudiants inscrits |
| `/campagnes/tableau-de-bord/`, `/campagnes/ma-liste/` | Directeur, sur sa liste seulement |
| `/admin/`, `/elections/liste/`, `/elections/creer/`, `/elections/importer/<id>/` | Administrateur |
| `/campagnes/admin/nouvelle/`, `/campagnes/admin/validation/`, `/resultats/admin/<id>/` | Administrateur |

## Structure du projet

```
config/        réglages, routes principales, admin de Django, pages publiques
comptes/       utilisateurs, connexion, rôles
elections/     calendrier, liste électorale, import, étapes du vote
campagnes/     listes candidates, membres, programmes, suivi du dossier
vote/          vote unique et bulletins anonymes
resultats/     dépouillement, publication, exports
templates/     modèles de pages, pages d'erreur, morceaux communs, habillage de l'admin
locale/        textes français de Django, sans accents
static/        css (commun, site, admin et mobile) et images
```

## Sécurité

- **Pages cachées :** l'administration et l'espace directeur répondent 404 à toute personne qui n'a pas le bon rôle.
- **Essais limités :** 5 mots de passe faux bloquent le compte pendant 15 minutes depuis la même adresse.
- **Mots de passe :** hachés par Django, 10 caractères au minimum. Le mot de passe de départ doit être changé avant tout.
- **Navigateur :** HTTPS obligatoire, politique CSP stricte, site impossible à afficher dans un autre.
- **Fichiers :** type et taille vérifiés, programme PDF visible seulement après validation.
- **Secrets :** ils restent dans `.env` ou dans Render, jamais sur Git.

Le code se trouve dans `config/securite.py`. Les compteurs d'essais supposent un seul processus (`--workers 1` dans `render.yaml`).

## Tests

```bash
python -m pytest                 # tous les tests
python -m pytest resultats       # une seule application
ruff check .                     # style du code
```

Les tests utilisent une base temporaire en mémoire : ils ne touchent jamais la base Neon.

## Équipe et branches

| Membre | Applications | Branche |
|---|---|---|
| Samir | `comptes`, `elections` | `samir/comptes-elections` |
| Mame Awa | `campagnes`, `vote` | `mame-awa/campagnes-vote` |
| Fustel | `resultats`, interface commune, intégration | `fustel/resultats-front` |

| Branche commune | Usage |
|---|---|
| `develop` | Version de test, où le travail du groupe est réuni |
| `main` | Version stable pour le rendu |

## Règles de travail

- Chacun travaille sur sa branche et dans ses propres dossiers.
- Seul Fustel lance `migrate` sur la base commune, depuis `develop`.
- Les chemins d'une application s'ajoutent dans son `urls.py`, pas dans `config/urls.py`.
- Dans le CSS, les couleurs s'écrivent par leur nom (`midnightblue`, `royalblue`).
- Le fichier `.env` et les mots de passe ne vont jamais sur Git.
