"""Protections communes : pages cachees, en-tetes de securite et limite des essais."""

import hashlib
import logging

from django.conf import settings
from django.contrib import admin
from django.core.cache import cache
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.views.defaults import page_not_found

journal = logging.getLogger("bde.securite")

# Pour toute personne qui n'est pas administrateur, ces adresses n'existent pas.
ZONES_ADMIN = (
    "/admin",
    "/campagnes/admin",
    "/elections/liste",
    "/elections/creer",
    "/elections/importer",
    "/resultats/admin",
)

A_CHANGER = "mot_de_passe_a_changer"

# Le navigateur refuse tout ce qui ne vient pas du site ou de ces adresses.
POLITIQUE_CSP = "; ".join(
    [
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com"
        " https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/"
        " https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/",
        "font-src 'self' https://fonts.gstatic.com"
        " https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/",
        "img-src 'self' data:",
        "connect-src 'self'",
        "form-action 'self'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
    ]
)

DUREE_BLOCAGE = 15 * 60


class ProtectionMiddleware:
    """Cache l'administration et ajoute les en-tetes de securite."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        connecte = "_auth_user_id" in request.session
        if _est_dans(request.path_info, ZONES_ADMIN) and not admin.site.has_permission(request):
            reponse = page_not_found(request, Http404())
        elif request.session.get(A_CHANGER) and not _autorise_avant_changement(request):
            reponse = redirect("comptes:mot_de_passe")
        else:
            reponse = self.get_response(request)

        reponse.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if reponse.headers.get("Content-Type", "").startswith("text/html"):
            reponse.headers["Content-Security-Policy"] = POLITIQUE_CSP
        if connecte:
            # Sur un ordinateur partage, le bouton « retour » ne montre plus rien.
            reponse.headers.setdefault("Cache-Control", "private, no-store")
        return reponse


def _est_dans(chemin, zones):
    """Vrai pour la zone elle-meme et pour tout ce qu'elle contient."""
    return any(chemin == zone or chemin.startswith(f"{zone}/") for zone in zones)


def _autorise_avant_changement(request):
    """Pages ouvertes tant que le mot de passe de depart n'est pas change."""
    pages = (reverse("comptes:mot_de_passe"), reverse("comptes:deconnexion"))
    return request.path_info in pages or request.path_info.startswith("/menu/")


def adresse_ip(request):
    """Adresse du visiteur. Sur Render, Cloudflare la donne et refuse les fausses."""
    if settings.ADRESSE_RENDER:
        return request.headers.get("CF-Connecting-IP") or request.META["REMOTE_ADDR"]
    return request.META["REMOTE_ADDR"]


class Limite:
    """Compte les essais pendant 15 minutes, a partir du premier."""

    def __init__(self, nom, valeur, maximum):
        empreinte = hashlib.sha256(valeur.encode()).hexdigest()
        self.nom, self.cle, self.maximum = nom, f"essais:{nom}:{empreinte}", maximum

    @property
    def atteinte(self):
        """Vrai s'il faut refuser l'essai suivant."""
        return cache.get(self.cle, 0) >= self.maximum

    def compter(self):
        """Ajoute un essai."""
        cache.add(self.cle, 0, DUREE_BLOCAGE)
        try:
            nombre = cache.incr(self.cle)
        except ValueError:
            # Le compteur vient d'expirer : on repart de zero.
            cache.set(self.cle, 1, DUREE_BLOCAGE)
            nombre = 1
        if nombre == self.maximum:
            journal.warning("Trop d'essais (%s) : blocage de 15 minutes.", self.nom)

    def effacer(self):
        """Oublie les essais, apres une connexion reussie."""
        cache.delete(self.cle)


def limites_de_connexion(request, identifiant):
    """Trois limites : ce compte depuis ici, ce compte partout, et cette adresse."""
    ip, compte = adresse_ip(request), identifiant.strip().lower()
    return [
        Limite("compte et adresse", f"{compte}|{ip}", 5),
        Limite("compte", compte, 30),
        # Toute l'ecole peut partager la meme adresse : la limite reste large.
        Limite("adresse", ip, 60),
    ]
