# Application campagnes

Responsable : Mame Awa

Gère les listes candidates, leur programme et leur validation par l'administrateur.

## Modèles

| Modèle | Rôle | Champs principaux |
|---|---|---|
| `Candidature` | Une liste candidate à une élection | election, nom_liste, slogan, logo, directeur, statut |
| `MembreListe` | Un membre d'une liste | candidature, nom, poste |
| `Programme` | Le programme d'une liste (un par liste) | resume, axes, document_pdf, statut_validation, commentaire_admin |

Statuts d'une candidature : brouillon, soumise, validée, refusée.
Statuts d'un programme : brouillon, soumis, validé, à corriger.

Contraintes : un nom de liste est unique par élection, et un directeur ne dirige qu'une liste par élection.

## Pages

| Adresse | Accès | Contenu |
|---|---|---|
| `/campagnes/` | Connecté | Les listes validées |
| `/campagnes/<id>/` | Connecté | Fiche d'une liste validée, avec ses membres |
| `/campagnes/<id>/programme/` | Connecté | Programme, visible seulement s'il est validé |
| `/campagnes/ma-liste/` | Directeur | Modifier sa liste et ses membres |
| `/campagnes/ma-liste/programme/` | Directeur | Rédiger et soumettre son programme |
| `/campagnes/admin/nouvelle/` | Admin | Enregistrer une liste et lui associer un directeur |
| `/campagnes/admin/validation/` | Admin | Valider, refuser ou demander une correction |

## Règles respectées

- **R4** : un programme n'est visible qu'après validation (404 sinon). Liste et programme ne sont plus modifiables dès que le vote est ouvert, et ce contrôle est fait côté serveur (403).
- Toute modification repasse la liste ou le programme en brouillon : l'administrateur doit les revalider.
- Les rôles sont vérifiés dans chaque vue, pas seulement dans le menu.
- Une demande de correction d'un programme exige un commentaire.

## Tests

`python -m pytest campagnes`