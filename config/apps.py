"""Active notre version de l'admin."""

from django.contrib.admin.apps import AdminConfig


class AdministrationConfig(AdminConfig):
    """L'admin de Django, avec le tableau de bord de BDE-Vote en page d'accueil."""

    default_site = "config.admin.AdministrationBDE"
