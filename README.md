# BDE-Vote

Application Django de gestion des elections du Bureau des Etudiants.
Python 3.12 - Django 5.2 - PostgreSQL - Bootstrap 5

## Qui fait quoi

| Membre | Applications | Branche |
|---|---|---|
| Samir | comptes, elections | `samir/comptes-elections` |
| Mame Awa | campagnes, vote | `mame-awa/campagnes-vote` |
| Fustel | resultats + base.html + integration | `fustel/resultats-front` |

Branches communes : 
`develop`: Version de test du projet
`main`: version stable pour le rendu de l'application.
`samir/comptes-elections` : Branche de samir
`mame-awa/campagnes-vote` : Branche de awa
 `fustel/resultats-front` : branche de fustel
## Installer le projet

1. Creer l'environnement : `python -m venv venv`
2. L'activer : `venv\Scripts\activate` (Windows) ou `source venv/bin/activate` (Mac/Linux)
3. Installer : `pip install -r requirements.txt`
4. Copier `.env.example` en `.env` et mettre la vraie `DATABASE_URL` (donnee par Fustel)
5. Lancer : `python manage.py runserver`, puis ouvrir http://127.0.0.1:8000

## Regles simples

- Une seule base de donnees pour tout le groupe (celle de `DATABASE_URL`).
- On travaille seulement dans ses propres dossiers.
- `makemigrations` sur sa branche ; `migrate` sur la base commune seulement par Fustel, depuis `develop`.
- Les chemins d'une application s'ajoutent dans son `urls.py`, pas dans `config/urls.py`.
- Le fichier `.env` ne va jamais sur Git.

## Structure

```
bde_vote/
  config/        reglages du projet (settings.py, urls.py)
  comptes/       Samir
  elections/     Samir
  campagnes/     Mame Awa
  vote/          Mame Awa
  resultats/     Fustel
  templates/     base.html (page commune) et accueil.html
  static/        css et js communs
  fixtures/      donnees de test communes
```
