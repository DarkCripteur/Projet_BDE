from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CandidatureForm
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


@login_required
def ma_liste(request):
    if request.user.role != "directeur":
        raise PermissionDenied

    candidature = get_object_or_404(Candidature, directeur=request.user)
    modifiable = candidature.election.statut in ("preparation", "campagne")

    if request.method == "POST":
        if not modifiable:
            raise PermissionDenied
        form = CandidatureForm(request.POST, request.FILES, instance=candidature)
        if form.is_valid():
            candidature = form.save(commit=False)
            if "soumettre" in request.POST:
                candidature.statut = Candidature.Statut.SOUMISE
            candidature.save()
            messages.success(request, "Votre liste a été enregistrée.")
            return redirect("campagnes:ma_liste")
    else:
        form = CandidatureForm(instance=candidature)

    return render(
        request,
        "campagnes/ma_liste.html",
        {"form": form, "candidature": candidature, "modifiable": modifiable},
    )