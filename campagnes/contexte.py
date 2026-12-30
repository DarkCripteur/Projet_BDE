"""Notifications ajoutees a toutes les pages du directeur et de l'administrateur."""

from django.utils.functional import SimpleLazyObject

from .models import Candidature, Programme
from .services import candidature_du_directeur


def notifications(request):
    """Correction demandee au directeur, ou dossiers a valider par l'administrateur."""
    utilisateur = getattr(request, "user", None)
    if utilisateur is None or not utilisateur.is_authenticated:
        return {}
    if utilisateur.est_admin:
        return {"nb_a_valider": SimpleLazyObject(_nombre_a_valider)}
    if utilisateur.est_directeur:
        return {"correction_demandee": SimpleLazyObject(lambda: _correction(utilisateur))}
    return {}


def _nombre_a_valider():
    """Nombre de listes et de programmes en attente de reponse."""
    listes = Candidature.objects.filter(statut=Candidature.Statut.SOUMISE)
    programmes = Programme.objects.filter(statut_validation=Programme.Validation.SOUMIS)
    return listes.count() + programmes.count()


def _correction(directeur):
    """Vrai si la liste est refusee ou le programme a corriger."""
    candidature = candidature_du_directeur(directeur)
    if candidature is None or not candidature.election.est_modifiable:
        return False
    return (
        candidature.statut == Candidature.Statut.REFUSEE
        or Programme.objects.filter(
            candidature=candidature, statut_validation=Programme.Validation.A_CORRIGER
        ).exists()
    )
