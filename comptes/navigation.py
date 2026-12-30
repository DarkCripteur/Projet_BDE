"""Choix de l'espace selon le role."""

from django.urls import reverse


def page_d_accueil(utilisateur):
    """Adresse de l'espace qui correspond au role de la personne connectee."""
    if utilisateur.est_admin:
        return reverse("admin:index")
    if utilisateur.est_directeur:
        return reverse("campagnes:tableau_bord")
    return reverse("elections:accueil")
