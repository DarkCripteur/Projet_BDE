# Application vote

Responsable : Mame Awa

Gère le bulletin et l'enregistrement du vote d'un étudiant.

## Modèle

`Bulletin` : election, candidature (vide pour un vote blanc), vote_blanc.

Le bulletin n'a **aucun lien vers l'électeur**. Il ne garde ni date ni numéro d'ordre : son identifiant est tiré au hasard. C'est ce qui garantit l'anonymat.

## Pages

| Adresse | Accès | Contenu |
|---|---|---|
| `/vote/` | Étudiant inscrit | Une carte par liste validée, plus le vote blanc, puis une page pour relire son choix |
| `/vote/confirmation/` | Étudiant qui a voté | Message de confirmation, sans rappel du choix |

## Règles respectées

- **R1 :** seuls les étudiants inscrits sur la liste électorale peuvent voter.
- **R2 :** un seul vote par étudiant, définitif. Le champ `a_vote` de `InscriptionElectorale` est verrouillé (`select_for_update`) dans une transaction pour résister au double clic.
- **R3 :** le vote n'est possible que si l'élection est au statut « vote ouvert » et dans la plage horaire fixée.
- **R5 :** `a_vote` et le bulletin sont enregistrés dans la même transaction, sans lien entre les deux tables. Le choix n'est jamais réaffiché après le vote.

## Tests

`python -m pytest vote`
