"""Regles de gestion des elections, independantes des pages."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import Election, InscriptionElectorale

Statut = Election.Statut

ETAPES_SUIVANTES = {
    Statut.PREPARATION: Statut.CAMPAGNE,
    Statut.CAMPAGNE: Statut.VOTE_OUVERT,
    Statut.VOTE_OUVERT: Statut.CLOTURE,
}


class EtapeImpossible(Exception):
    """L'election ne peut pas passer a l'etape demandee."""


def election_du_moment():
    """L'election a montrer aux etudiants : vote ouvert, sinon campagne, sinon la derniere."""
    for statut in (Statut.VOTE_OUVERT, Statut.CAMPAGNE):
        election = Election.objects.filter(statut=statut).order_by("debut_vote").first()
        if election:
            return election
    return Election.objects.exclude(statut=Statut.PREPARATION).order_by("-debut_vote").first()


def participation(election):
    """Nombre d'inscrits et de votants, sans aucun detail des choix."""
    inscrits = election.inscriptions.count()
    votants = election.inscriptions.filter(a_vote=True).count()
    taux = round(votants / inscrits * 100, 2) if inscrits else 0
    return {"inscrits": inscrits, "votants": votants, "taux": taux}


@transaction.atomic
def avancer(election_id, nouveau_statut):
    """Fait passer l'election a l'etape suivante, apres verification."""
    election = Election.objects.select_for_update().get(pk=election_id)

    if ETAPES_SUIVANTES.get(election.statut) != nouveau_statut:
        raise EtapeImpossible(
            f"Action impossible : l'election est au statut « {election.get_statut_display()} »."
        )
    if nouveau_statut == Statut.VOTE_OUVERT:
        _verifier_ouverture(election)

    election.statut = nouveau_statut
    election.save(update_fields=["statut"])
    return election


def _verifier_ouverture(election):
    """Il faut des inscrits et une heure de vote valide."""
    if not election.inscriptions.exists():
        raise EtapeImpossible("La liste electorale est vide : inscrivez d'abord des etudiants.")
    if not election.dans_la_plage_de_vote:
        debut = timezone.localtime(election.debut_vote)
        fin = timezone.localtime(election.fin_vote)
        raise EtapeImpossible(
            f"Le vote ne peut etre ouvert qu'entre le {debut:%d/%m/%Y a %H:%M} "
            f"et le {fin:%d/%m/%Y a %H:%M}. Modifiez le calendrier si besoin."
        )


def inscrire_tous_les_etudiants(election):
    """Ajoute a la liste electorale les etudiants actifs qui n'y sont pas encore."""
    Utilisateur = get_user_model()
    etudiants = Utilisateur.objects.filter(
        role=Utilisateur.Role.ETUDIANT, is_active=True, is_superuser=False
    ).exclude(inscriptions__election=election)

    nouvelles = [InscriptionElectorale(election=election, electeur=e) for e in etudiants]
    InscriptionElectorale.objects.bulk_create(nouvelles, ignore_conflicts=True)
    return len(nouvelles)
