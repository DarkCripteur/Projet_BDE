"""Enregistrement du vote : une seule fois, a l'heure, et sans lien avec l'electeur."""

from django.db import transaction

from campagnes.models import Candidature
from elections.models import Election, InscriptionElectorale

from .models import Bulletin


class VoteRefuse(Exception):
    """Le vote n'est pas ouvert, l'etudiant n'est pas inscrit, ou il a deja vote."""


@transaction.atomic
def voter(electeur, election_id, candidature_id=None):
    """Depose un bulletin. Sans candidature, c'est un vote blanc."""
    # Les verrous empechent une cloture au milieu du vote, et un double envoi de compter deux fois.
    election = Election.objects.select_for_update().get(pk=election_id)
    inscription = (
        InscriptionElectorale.objects.select_for_update()
        .filter(election=election, electeur=electeur)
        .first()
    )
    if not electeur.est_etudiant or inscription is None:
        raise VoteRefuse("Vous n'etes pas inscrit sur la liste electorale.")
    if inscription.a_vote:
        raise VoteRefuse("Vous avez deja vote. Un vote est definitif.")
    if not election.vote_possible:
        raise VoteRefuse("Le vote n'est pas ouvert en ce moment.")

    candidature = None
    if candidature_id is not None:
        candidature = Candidature.objects.filter(
            pk=candidature_id, election=election, statut=Candidature.Statut.VALIDEE
        ).first()
        if candidature is None:
            raise VoteRefuse("Cette liste ne participe pas a l'election.")

    # Deux ecritures separees : qui a vote d'un cote, ce qui a ete vote de l'autre.
    inscription.a_vote = True
    inscription.save(update_fields=["a_vote"])
    Bulletin.objects.create(
        election=election, candidature=candidature, vote_blanc=candidature is None
    )
    return inscription
