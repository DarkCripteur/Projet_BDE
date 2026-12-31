"""Pages des resultats, du depouillement et des exports."""

from django.contrib import admin, messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from comptes.mixins import admin_requis
from elections.models import Election

from . import exports, services
from .models import PublicationResultat


def liste_resultats(request):
    """Page « Resultats » : les elections publiees."""
    publications = PublicationResultat.objects.filter(
        election__statut=Election.Statut.PUBLIE
    ).select_related("election")
    return render(request, "resultats/liste.html", {"publications": publications})


def resultats_publics(request, election_id):
    """Avant la publication, la page existe mais ne montre aucun chiffre (R6)."""
    election = get_object_or_404(
        Election.objects.exclude(statut=Election.Statut.PREPARATION), pk=election_id
    )
    publication = PublicationResultat.objects.filter(election=election).first()

    if election.statut != Election.Statut.PUBLIE or publication is None:
        return render(request, "resultats/en_attente.html", {"election": election})

    contexte = services.calculer_resultats(election)
    contexte["publication"] = publication
    contexte["anneau"] = _anneau(contexte)
    return render(request, "resultats/publics.html", contexte)


@admin_requis
def administration_resultats(request, election_id):
    """Page de depouillement, pour l'administrateur."""
    election = get_object_or_404(Election, pk=election_id)
    contexte = {
        **admin.site.each_context(request),
        "title": "Depouillement",
        "election": election,
    }
    if election.est_depouillable:
        contexte["donnees"] = services.calculer_resultats(election)
    return render(request, "resultats/administration.html", contexte)


@admin_requis
@require_POST
def publier_resultats(request, election_id):
    """Rend les resultats visibles par tous."""
    get_object_or_404(Election, pk=election_id)
    try:
        services.publier(election_id, request.user)
    except services.PublicationImpossible as erreur:
        messages.error(request, str(erreur))
    else:
        messages.success(request, "Les resultats sont publies.")
    return redirect("resultats:administration", election_id=election_id)


@admin_requis
def exporter_resultats(request, election_id):
    """Telecharge les resultats en PDF ou en Excel."""
    election = get_object_or_404(Election, pk=election_id)
    if not election.est_depouillable:
        raise Http404("Le vote doit etre cloture.")

    resultats = services.calculer_resultats(election)
    format_demande = request.GET.get("format", "xlsx")

    if format_demande == "pdf":
        contenu, type_mime = exports.exporter_pdf(resultats), exports.TYPE_PDF
    elif format_demande == "xlsx":
        contenu, type_mime = exports.exporter_excel(resultats), exports.TYPE_EXCEL
    else:
        raise Http404("Format d'export inconnu.")

    nom_fichier = f"resultats-bde-{election.annee_universitaire}.{format_demande}"
    return HttpResponse(
        contenu,
        content_type=type_mime,
        headers={"Content-Disposition": f'attachment; filename="{nom_fichier}"'},
    )


def _anneau(resultats):
    """Ecrit le degrade CSS de l'anneau : une part de couleur par liste, puis les blancs."""
    parts = [(liste["couleur"], liste["pourcentage"]) for liste in resultats["listes"]]
    parts.append(("silver", resultats["pourcentage_blancs"]))

    debut, morceaux = 0, []
    for couleur, pourcentage in parts:
        fin = debut + pourcentage
        morceaux.append(f"{couleur} {debut:.2f}% {fin:.2f}%")
        debut = fin
    return f"conic-gradient({', '.join(morceaux)})"
