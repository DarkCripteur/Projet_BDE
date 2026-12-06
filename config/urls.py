from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

# Chaque application a son propre urls.py : chacun ajoute ses chemins
# dans SON fichier, sans toucher a celui-ci.
urlpatterns = [
    path("admin/", admin.site.urls),
    path("", TemplateView.as_view(template_name="accueil.html"), name="accueil"),
    path("comptes/", include("comptes.urls")),
    path("elections/", include("elections.urls")),
    path("campagnes/", include("campagnes.urls")),
    path("vote/", include("vote.urls")),
    path("resultats/", include("resultats.urls")),
]
