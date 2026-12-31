"""Depouillement : transforme les bulletins anonymes en resultats."""

from django.db import transaction
from django.db.models import Count, Q

from elections.models import Election
from elections.services import participation

from .models import PublicationResultat

# Une couleur par liste, toujours la meme. Au-dela, le tableau suffit a les distinguer.
COULEURS = ["royalblue", "darkorange", "seagreen", "mediumvioletred"]


class PublicationImpossible(Exception):
    """Seule une election cloturee peut etre publiee."""


def calculer_resultats(election):
    """
    Voix par liste, votes blancs et participation.

    Les pourcentages portent sur tous les bulletins, blancs compris : leur
    total fait donc 100 %. Les memes chiffres servent aux pages et aux exports.
    """
    if not election.est_depouillable:
        raise ValueError("Le depouillement est disponible uniquement apres la cloture.")

    bulletins = election.bulletins.all()
    total_bulletins = bulletins.count()
    total_blancs = bulletins.filter(vote_blanc=True).count()

    # Une liste refusee n'apparait pas, sauf si elle a recu des bulletins :
    # les cacher fausserait le total.
    candidatures = (
        election.candidatures.annotate(voix=Count("bulletins"))
        .filter(Q(statut="validee") | Q(voix__gt=0))
        .order_by("-voix", "nom_liste")
    )
    listes = [
        {
            "nom": candidature.nom_liste,
            "slogan": candidature.slogan,
            "logo": candidature.logo,
            "voix": candidature.voix,
            "pourcentage": _pourcentage(candidature.voix, total_bulletins),
        }
        for candidature in candidatures
    ]

    # La couleur suit la liste, pas son classement.
    for rang, liste in enumerate(sorted(listes, key=lambda liste: liste["nom"])):
        liste["couleur"] = COULEURS[rang] if rang < len(COULEURS) else "slategray"

    meilleur_score = listes[0]["voix"] if listes else 0
    en_tete = [liste for liste in listes if liste["voix"] == meilleur_score > 0]
    for liste in listes:
        liste["en_tete"] = liste in en_tete

    chiffres = participation(election)
    return {
        "election": election,
        "listes": listes,
        "liste_elue": en_tete[0] if len(en_tete) == 1 else None,
        "egalite": en_tete if len(en_tete) > 1 else [],
        "total_inscrits": chiffres["inscrits"],
        "total_votants": chiffres["votants"],
        "participation": chiffres["taux"],
        "total_bulletins": total_bulletins,
        "total_blancs": total_blancs,
        "total_exprimes": total_bulletins - total_blancs,
        "pourcentage_blancs": _pourcentage(total_blancs, total_bulletins),
        "est_coherent": chiffres["votants"] == total_bulletins,
    }


@transaction.atomic
def publier(election_id, auteur):
    """Rend les resultats publics et fait passer l'election au statut publie."""
    election = Election.objects.select_for_update().get(pk=election_id)
    if election.statut != Election.Statut.CLOTURE:
        raise PublicationImpossible("Seule une election cloturee peut etre publiee.")

    PublicationResultat.objects.get_or_create(election=election, defaults={"publie_par": auteur})
    election.statut = Election.Statut.PUBLIE
    election.save(update_fields=["statut"])
    return election


def _pourcentage(partie, total):
    """Part du total, en pourcentage."""
    return round(partie / total * 100, 2) if total else 0
