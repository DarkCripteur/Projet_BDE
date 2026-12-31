"""Regles du dossier de campagne : fiche de la liste, membres, programme, soumission."""

from django.db import transaction

from elections.models import Election

from .models import Candidature, Programme, SuiviDossier

Statut = Candidature.Statut
Validation = Programme.Validation
Etape = SuiviDossier.Etape


class DossierBloque(Exception):
    """Le dossier est incomplet, deja envoye, ou le vote est ouvert."""


def candidature_du_directeur(directeur):
    """La liste a preparer en ce moment ; sinon, celle de l'election la plus recente."""
    candidatures = directeur.candidatures.select_related("election").order_by(
        "-election__debut_vote"
    )
    en_preparation = [c for c in candidatures if c.election.est_modifiable]
    return (en_preparation or list(candidatures) or [None])[0]


def programme_de(candidature):
    """Le programme de la liste, ou un programme vide qui n'est pas encore enregistre."""
    return Programme.objects.filter(candidature=candidature).first() or Programme(
        candidature=candidature
    )


def noter(candidature, etape, message):
    """Ajoute une ligne a l'historique du dossier."""
    SuiviDossier.objects.create(candidature=candidature, etape=etape, message=message)


def progression(candidature):
    """Les etapes du dossier et le pourcentage deja fait."""
    programme = programme_de(candidature)
    etapes = [
        {"nom": "Fiche de la liste", "faite": candidature.fiche_complete},
        {"nom": "Membres", "faite": candidature.membres.exists()},
        {"nom": "Programme electoral", "faite": programme.est_complet},
        {"nom": "Soumission", "faite": est_soumis(candidature, programme)},
    ]
    faites = sum(etape["faite"] for etape in etapes)
    return {"etapes": etapes, "pourcentage": round(faites / len(etapes) * 100)}


def est_soumis(candidature, programme):
    """Plus rien a envoyer : tout est en attente de reponse ou deja valide."""
    return candidature.statut in (
        Statut.SOUMISE,
        Statut.VALIDEE,
    ) and programme.statut_validation in (Validation.SOUMIS, Validation.VALIDE)


def _verrouiller(candidature):
    """L'ouverture du vote et une modification ne peuvent pas se croiser."""
    election = Election.objects.select_for_update().get(pk=candidature.election_id)
    if not election.est_modifiable:
        raise DossierBloque("Le vote est ouvert ou termine : le dossier ne change plus.")


@transaction.atomic
def modifier_liste(candidature, enregistrer, message):
    """Toute modification de la liste demande une nouvelle validation."""
    _verrouiller(candidature)
    enregistrer()
    candidature.statut = Statut.BROUILLON
    candidature.save()
    noter(candidature, Etape.ENREGISTREMENT, message)


@transaction.atomic
def modifier_programme(programme):
    """Meme regle que pour la liste : un programme modifie repasse en brouillon."""
    _verrouiller(programme.candidature)
    programme.statut_validation = Validation.BROUILLON
    programme.save()
    noter(programme.candidature, Etape.ENREGISTREMENT, "Le programme a ete enregistre.")


@transaction.atomic
def soumettre(candidature):
    """Envoie a l'administration ce qui n'est pas encore valide."""
    _verrouiller(candidature)
    candidature.refresh_from_db()
    programme = programme_de(candidature)

    if est_soumis(candidature, programme):
        raise DossierBloque("Votre dossier est deja soumis.")
    manquantes = [
        etape["nom"] for etape in progression(candidature)["etapes"][:3] if not etape["faite"]
    ]
    if manquantes:
        raise DossierBloque("Il reste a completer : " + ", ".join(manquantes) + ".")

    if candidature.statut != Statut.VALIDEE:
        candidature.statut = Statut.SOUMISE
        candidature.save(update_fields=["statut"])
    if programme.statut_validation != Validation.VALIDE:
        programme.statut_validation = Validation.SOUMIS
        programme.save(update_fields=["statut_validation"])
    noter(candidature, Etape.SOUMISSION, "Le dossier attend la reponse de l'administration.")
