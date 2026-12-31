"""Routes principales : chaque application garde ses propres chemins."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from .views import accueil, fichier, menu, mon_espace

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", accueil, name="accueil"),
    path("mon-espace/", mon_espace, name="mon_espace"),
    path("menu/ouvert/", menu, {"etat": "ouvert"}, name="menu_ouvert"),
    path("menu/reduit/", menu, {"etat": "reduit"}, name="menu_reduit"),
    path("a-propos/", TemplateView.as_view(template_name="a_propos.html"), name="a_propos"),
    path("nos-missions/", TemplateView.as_view(template_name="missions.html"), name="missions"),
    path("comptes/", include("comptes.urls")),
    path("elections/", include("elections.urls")),
    path("campagnes/", include("campagnes.urls")),
    path("vote/", include("vote.urls")),
    path("resultats/", include("resultats.urls")),
    path("media/<path:chemin>", fichier, name="fichier"),
]
