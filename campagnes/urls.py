"""Adresses qui commencent par /campagnes/."""

from django.urls import path

from . import views

app_name = "campagnes"

urlpatterns = [
    path("", views.liste_listes, name="liste"),
    path("programmes/", views.liste_programmes, name="programmes"),
    path("admin/nouvelle/", views.nouvelle_liste, name="nouvelle_liste"),
    path("admin/validation/", views.validation, name="validation"),
    path("<int:pk>/", views.fiche_liste, name="fiche"),
    path("<int:pk>/programme/", views.programme_liste, name="programme"),
    path("tableau-de-bord/", views.tableau_bord, name="tableau_bord"),
    path("ma-liste/", views.ma_liste, name="ma_liste"),
    path("ma-liste/membres/", views.membres, name="membres"),
    path("ma-liste/membres/<int:pk>/", views.membre_modifier, name="membre_modifier"),
    path("ma-liste/membres/<int:pk>/retirer/", views.membre_retirer, name="membre_retirer"),
    path("ma-liste/programme/", views.mon_programme, name="mon_programme"),
    path("ma-liste/soumission/", views.soumission, name="soumission"),
    path("ma-liste/historique/", views.historique, name="historique"),
]
