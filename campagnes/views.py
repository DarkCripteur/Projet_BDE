"""Pages des listes candidates et du directeur de campagne."""

from functools import wraps

from django.contrib import admin, messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from comptes.mixins import admin_requis, directeur_requis
from elections.models import Election
from elections.services import election_du_moment

from . import services
from .forms import CandidatureForm, MembreForm, NouvelleCandidatureForm, ProgrammeForm
from .models import Candidature, MembreListe, Programme


def _listes_visibles():
    """Listes validees que les etudiants peuvent voir."""
    return (
        Candidature.objects.filter(statut=Candidature.Statut.VALIDEE)
        .exclude(election__statut=Election.Statut.PREPARATION)
        .select_related("election", "directeur", "programme")
    )


@login_required
def liste_listes(request):
    """Page « Listes candidates », avec la recherche."""
    election = election_du_moment()
    recherche = request.GET.get("q", "").strip()
    candidatures = _listes_visibles().filter(election=election).order_by("nom_liste")
    if recherche:
        candidatures = candidatures.filter(nom_liste__icontains=recherche)
    return render(
        request,
        "campagnes/liste.html",
        {"election": election, "candidatures": candidatures, "recherche": recherche},
    )


@login_required
def liste_programmes(request):
    """Page « Programmes » : tous les programmes valides."""
    election = election_du_moment()
    candidatures = _listes_visibles().filter(
        election=election, programme__statut_validation=Programme.Validation.VALIDE
    )
    return render(
        request,
        "campagnes/programmes.html",
        {"election": election, "candidatures": candidatures.order_by("nom_liste")},
    )


@login_required
def fiche_liste(request, pk):
    """Page d'une liste : membres et directeur."""
    candidature = get_object_or_404(_listes_visibles().prefetch_related("membres"), pk=pk)
    return render(request, "campagnes/fiche.html", {"candidature": candidature})


@login_required
def programme_liste(request, pk):
    """Page du programme d'une liste."""
    candidature = get_object_or_404(_listes_visibles(), pk=pk)
    programme = get_object_or_404(
        Programme,
        candidature=candidature,
        statut_validation=Programme.Validation.VALIDE,
    )
    axes = [axe.strip(" -•") for axe in programme.axes.splitlines() if axe.strip(" -•")]
    return render(
        request,
        "campagnes/programme.html",
        {"candidature": candidature, "programme": programme, "axes": axes},
    )


def avec_ma_liste(vue):
    """Donne a la vue la liste du directeur connecte, ou explique qu'il n'en a pas encore."""

    @directeur_requis
    @wraps(vue)
    def vue_du_directeur(request, *args, **kwargs):
        candidature = services.candidature_du_directeur(request.user)
        if candidature is None:
            return render(request, "campagnes/sans_liste.html")
        try:
            return vue(request, candidature, *args, **kwargs)
        except services.DossierBloque as erreur:
            messages.error(request, str(erreur))
            return redirect("campagnes:tableau_bord")

    return vue_du_directeur


@avec_ma_liste
def tableau_bord(request, candidature):
    """Tableau de bord du directeur."""
    return render(
        request,
        "campagnes/tableau_bord.html",
        {
            "candidature": candidature,
            "programme": services.programme_de(candidature),
            "progression": services.progression(candidature),
            "nb_membres": candidature.membres.count(),
            "suivi": candidature.suivi.all()[:4],
        },
    )


@avec_ma_liste
def ma_liste(request, candidature):
    """Le directeur modifie la fiche de sa liste."""
    if request.method == "POST":
        form = CandidatureForm(request.POST, request.FILES, instance=candidature)
        if form.is_valid():
            if form.has_changed():
                services.modifier_liste(
                    candidature, form.save, "La fiche de la liste a ete enregistree."
                )
            messages.success(request, "Votre liste a ete enregistree.")
            return redirect("campagnes:ma_liste")
    else:
        form = CandidatureForm(instance=candidature)

    # Une saisie refusee ne doit pas changer le nom ou le logo affiches dans la page.
    actuelle = Candidature.objects.select_related("election").get(pk=candidature.pk)
    return render(request, "campagnes/ma_liste.html", {"form": form, "candidature": actuelle})


@avec_ma_liste
def membres(request, candidature):
    """Affiche les membres et en ajoute un."""
    form = MembreForm(request.POST or None, instance=MembreListe(candidature=candidature))
    if request.method == "POST" and form.is_valid():
        nom = form.cleaned_data["nom_complet"]
        services.modifier_liste(candidature, form.save, f"{nom} a rejoint la liste.")
        messages.success(request, f"{nom} fait maintenant partie de la liste.")
        return redirect("campagnes:membres")
    return render(
        request,
        "campagnes/membres.html",
        {"candidature": candidature, "membres": candidature.membres.all(), "form": form},
    )


@avec_ma_liste
def membre_modifier(request, candidature, pk):
    """Modifie un membre de la liste."""
    membre = get_object_or_404(candidature.membres, pk=pk)
    form = MembreForm(request.POST or None, instance=membre)
    if request.method == "POST" and form.is_valid():
        if form.has_changed():
            nom = form.cleaned_data["nom_complet"]
            services.modifier_liste(candidature, form.save, f"La fiche de {nom} a change.")
        messages.success(request, "Le membre a ete modifie.")
        return redirect("campagnes:membres")
    return render(
        request, "campagnes/membre_formulaire.html", {"candidature": candidature, "form": form}
    )


@avec_ma_liste
@require_POST
def membre_retirer(request, candidature, pk):
    """Retire un membre de la liste."""
    membre = get_object_or_404(candidature.membres, pk=pk)
    message = f"{membre.nom_complet} ne fait plus partie de la liste."
    services.modifier_liste(candidature, membre.delete, message)
    messages.success(request, message)
    return redirect("campagnes:membres")


@avec_ma_liste
def mon_programme(request, candidature):
    """Le directeur redige son programme."""
    programme = services.programme_de(candidature)
    if request.method == "POST":
        form = ProgrammeForm(request.POST, request.FILES, instance=programme)
        if form.is_valid():
            if form.has_changed():
                services.modifier_programme(form.save(commit=False))
            messages.success(request, "Votre programme a ete enregistre.")
            suite = "soumission" if "soumettre" in request.POST else "mon_programme"
            return redirect(f"campagnes:{suite}")
    else:
        form = ProgrammeForm(instance=programme)
    return render(
        request,
        "campagnes/mon_programme.html",
        {"form": form, "candidature": candidature, "programme": programme},
    )


@avec_ma_liste
def soumission(request, candidature):
    """Montre l'avancement et envoie le dossier."""
    if request.method == "POST":
        services.soumettre(candidature)
        messages.success(request, "Votre dossier a ete envoye a l'administration.")
        return redirect("campagnes:soumission")

    programme = services.programme_de(candidature)
    progression = services.progression(candidature)
    est_soumis = services.est_soumis(candidature, programme)
    est_valide = (
        candidature.statut == Candidature.Statut.VALIDEE
        and programme.statut_validation == Programme.Validation.VALIDE
    )
    return render(
        request,
        "campagnes/soumission.html",
        {
            "candidature": candidature,
            "programme": programme,
            "progression": progression,
            "est_complet": all(etape["faite"] for etape in progression["etapes"][:3]),
            "est_soumis": est_soumis,
            "est_valide": est_valide,
        },
    )


@avec_ma_liste
def historique(request, candidature):
    """Toutes les etapes et reponses de l'administration."""
    return render(
        request,
        "campagnes/historique.html",
        {
            "candidature": candidature,
            "programme": services.programme_de(candidature),
            "suivi": candidature.suivi.all(),
        },
    )


@admin_requis
def nouvelle_liste(request):
    """L'administrateur enregistre une liste et lui associe un directeur."""
    form = NouvelleCandidatureForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La liste a ete enregistree.")
        return redirect("campagnes:nouvelle_liste")
    contexte = admin.site.each_context(request)
    return render(
        request,
        "campagnes/nouvelle_liste.html",
        {**contexte, "title": "Enregistrer une liste", "form": form},
    )


@admin_requis
def validation(request):
    """L'administrateur repond aux listes et aux programmes soumis."""
    if request.method == "POST":
        try:
            messages.success(request, _decider(request.POST))
        except services.DossierBloque as erreur:
            messages.error(request, str(erreur))
        return redirect("campagnes:validation")

    candidatures = Candidature.objects.filter(statut=Candidature.Statut.SOUMISE)
    programmes = Programme.objects.filter(statut_validation=Programme.Validation.SOUMIS)
    return render(
        request,
        "campagnes/validation.html",
        {
            **admin.site.each_context(request),
            "title": "Validation",
            "candidatures": candidatures.select_related("directeur").prefetch_related("membres"),
            "programmes": programmes.select_related("candidature"),
        },
    )


def _decider(donnees):
    """Applique la decision envoyee et renvoie le message a afficher."""
    pk = donnees.get("pk", "")
    if not pk.isdecimal():
        raise Http404
    commentaire = donnees.get("commentaire", "").strip()
    decision = (donnees.get("type"), donnees.get("action"))

    if decision in (("candidature", "valider"), ("candidature", "refuser")):
        valider = decision[1] == "valider"
        services.decider_liste(get_object_or_404(Candidature, pk=pk), valider, commentaire)
        return "Liste validee." if valider else "Liste refusee."
    if decision in (("programme", "valider"), ("programme", "corriger")):
        valider = decision[1] == "valider"
        services.decider_programme(get_object_or_404(Programme, pk=pk), valider, commentaire)
        return "Programme valide." if valider else "Correction demandee."
    raise Http404
