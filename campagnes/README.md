# Application campagnes

Responsable : Mame Awa

Gère les listes candidates, leurs membres, leur programme et leur validation par l'administrateur.

## Modèles

| Modèle | Rôle | Champs principaux |
|---|---|---|
| `Candidature` | Une liste candidate à une élection | election, nom_liste, slogan, logo, directeur, statut |
| `MembreListe` | Un membre d'une liste | candidature, nom_complet, matricule, fonction |
| `Programme` | Le programme d'une liste (un par liste) | resume, axes, document_pdf, statut_validation, commentaire_admin |
| `SuiviDossier` | L'historique du dossier | candidature, etape, message, date |

Statuts d'une candidature : brouillon, soumise, validée, refusée.
Statuts d'un programme : brouillon, soumis, validé, à corriger.

Contraintes : un nom de liste est unique par élection, un directeur ne dirige qu'une liste par élection et un matricule n'apparaît qu'une fois par liste.

## Pages

| Adresse | Accès | Contenu |
|---|---|---|
| `/campagnes/` | Connecté | Les listes validées, avec la recherche |
| `/campagnes/programmes/` | Connecté | Les programmes validés |
| `/campagnes/<id>/` | Connecté | Fiche d'une liste validée, avec ses membres |
| `/campagnes/<id>/programme/` | Connecté | Programme, visible seulement s'il est validé |
| `/campagnes/tableau-de-bord/` | Directeur | Avancement du dossier |
| `/campagnes/ma-liste/` | Directeur | Modifier le nom, le slogan et le logo |
| `/campagnes/ma-liste/membres/` | Directeur | Ajouter, modifier ou retirer un membre |
| `/campagnes/ma-liste/programme/` | Directeur | Rédiger son programme |
| `/campagnes/ma-liste/soumission/` | Directeur | Envoyer le dossier à l'administrateur |
| `/campagnes/ma-liste/historique/` | Directeur | Réponses de l'administrateur |
| `/campagnes/admin/nouvelle/` | Admin | Enregistrer une liste et lui associer un directeur |
| `/campagnes/admin/validation/` | Admin | Valider, refuser ou demander une correction |

## Règles respectées

- **R4 :** un programme n'est visible qu'après validation (404 sinon). La liste et le programme ne sont plus modifiables dès que le vote est ouvert, et ce contrôle est fait côté serveur.
- Toute modification repasse la liste ou le programme en brouillon : l'administrateur doit les revalider.
- Les rôles sont vérifiés dans chaque vue, pas seulement dans le menu.
- Un refus exige un motif et une demande de correction exige un commentaire.

## Tests

`python -m pytest campagnes`
