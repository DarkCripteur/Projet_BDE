from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Candidature


@login_required
def liste_listes(request):
    candidatures = Candidature.objects.filter(
        statut=Candidature.Statut.VALIDEE
    ).select_related("election", "directeur")
    return render(request, "campagnes/liste.html", {"candidatures": candidatures})