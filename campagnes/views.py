from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Candidature, Programme


@login_required
def liste_listes(request):
    candidatures = Candidature.objects.filter(
        statut=Candidature.Statut.VALIDEE
    ).select_related("election", "directeur")
    return render(request, "campagnes/liste.html", {"candidatures": candidatures})


@login_required
def fiche_liste(request, pk):
    candidature = get_object_or_404(
        Candidature.objects.select_related("directeur"),
        pk=pk,
        statut=Candidature.Statut.VALIDEE,
    )
    return render(request, "campagnes/fiche.html", {"candidature": candidature})

@login_required
def programme_liste(request, pk):
    candidature = get_object_or_404(
        Candidature, pk=pk, statut=Candidature.Statut.VALIDEE
    )
    programme = get_object_or_404(
        Programme,
        candidature=candidature,
        statut_validation=Programme.Validation.VALIDE,
    )
    return render(
        request,
        "campagnes/programme.html",
        {"candidature": candidature, "programme": programme},
    )