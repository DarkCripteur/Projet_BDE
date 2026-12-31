"""Pages generales du site."""

import posixpath

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.static import serve

from campagnes.models import Programme
from comptes.navigation import page_d_accueil


def accueil(request):
    """Page d'accueil du site public, visible par tous."""
    return render(request, "accueil.html")


@login_required
def mon_espace(request):
    """Envoie la personne connectee vers l'espace de son role."""
    return redirect(page_d_accueil(request.user))


def menu(request, etat):
    """Retient si la barre laterale est ouverte ou reduite (appelee par commun.css)."""
    reponse = HttpResponse(status=204, headers={"Cache-Control": "no-store"})
    reponse.set_cookie("menu", etat, max_age=31536000, httponly=True, samesite="Lax")
    return reponse


def fichier(request, chemin):
    """Les logos sont publics. Un programme PDF suit la regle de validation."""
    chemin = posixpath.normpath(chemin)
    if chemin.startswith("programmes/"):
        programme = get_object_or_404(Programme, document_pdf=chemin)
        if not programme.lisible_par(request.user):
            raise Http404
    elif not chemin.startswith("logos/"):
        raise Http404
    return serve(request, chemin, document_root=settings.MEDIA_ROOT)
