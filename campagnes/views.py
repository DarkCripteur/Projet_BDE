from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    CandidatureForm,
    MembreFormSet,
    NouvelleCandidatureForm,
    ProgrammeForm,
)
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
        formset = MembreFormSet(request.POST, instance=candidature)
        if form.is_valid() and formset.is_valid():
            candidature = form.save(commit=False)
            if "soumettre" in request.POST:
                candidature.statut = Candidature.Statut.SOUMISE
            else:
                candidature.statut = Candidature.Statut.BROUILLON
            candidature.save()
            formset.save()
            messages.success(request, "Votre liste a été enregistrée.")
            return redirect("campagnes:ma_liste")
    else:
        form = CandidatureForm(instance=candidature)
        formset = MembreFormSet(instance=candidature)

    return render(
        request,
        "campagnes/ma_liste.html",
        {
            "form": form,
            "formset": formset,
            "candidature": candidature,
            "modifiable": modifiable,
        },
    )


@login_required
def mon_programme(request):
    if request.user.role != "directeur":
        raise PermissionDenied

    candidature = get_object_or_404(Candidature, directeur=request.user)
    programme, _ = Programme.objects.get_or_create(candidature=candidature)
    modifiable = candidature.election.statut in ("preparation", "campagne")

    if request.method == "POST":
        if not modifiable:
            raise PermissionDenied
        form = ProgrammeForm(request.POST, request.FILES, instance=programme)
        if form.is_valid():
            programme = form.save(commit=False)
            if "soumettre" in request.POST:
                programme.statut_validation = Programme.Validation.SOUMIS
            else:
                programme.statut_validation = Programme.Validation.BROUILLON
            programme.save()
            messages.success(request, "Votre programme a été enregistré.")
            return redirect("campagnes:mon_programme")
    else:
        form = ProgrammeForm(instance=programme)

    return render(
        request,
        "campagnes/mon_programme.html",
        {"form": form, "programme": programme, "modifiable": modifiable},
    )


@login_required
def nouvelle_liste(request):
    if request.user.role != "admin":
        raise PermissionDenied

    if request.method == "POST":
        form = NouvelleCandidatureForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "La liste a été enregistrée.")
            return redirect("campagnes:nouvelle_liste")
    else:
        form = NouvelleCandidatureForm()

    return render(request, "campagnes/nouvelle_liste.html", {"form": form})


@login_required
def validation(request):
    if request.user.role != "admin":
        raise PermissionDenied

    if request.method == "POST":
        type_objet = request.POST.get("type")
        action = request.POST.get("action")
        commentaire = request.POST.get("commentaire", "").strip()

        if type_objet == "candidature":
            candidature = get_object_or_404(Candidature, pk=request.POST.get("pk"))
            if action == "valider":
                candidature.statut = Candidature.Statut.VALIDEE
                candidature.save()
                messages.success(request, "Liste validée.")
            elif action == "refuser":
                candidature.statut = Candidature.Statut.REFUSEE
                candidature.save()
                messages.success(request, "Liste refusée.")

        elif type_objet == "programme":
            programme = get_object_or_404(Programme, pk=request.POST.get("pk"))
            if action == "valider":
                programme.statut_validation = Programme.Validation.VALIDE
                programme.commentaire_admin = ""
                programme.save()
                messages.success(request, "Programme validé.")
            elif action == "corriger":
                if not commentaire:
                    messages.error(request, "Un commentaire est obligatoire.")
                else:
                    programme.statut_validation = Programme.Validation.A_CORRIGER
                    programme.commentaire_admin = commentaire
                    programme.save()
                    messages.success(request, "Correction demandée.")

        return redirect("campagnes:validation")

    candidatures = Candidature.objects.filter(
        statut=Candidature.Statut.SOUMISE
    ).select_related("election", "directeur")
    programmes = Programme.objects.filter(
        statut_validation=Programme.Validation.SOUMIS
    ).select_related("candidature")

    return render(
        request,
        "campagnes/validation.html",
        {"candidatures": candidatures, "programmes": programmes},
    )