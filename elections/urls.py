"""Adresses qui commencent par /elections/."""

from django.urls import path

from . import views

app_name = "elections"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("liste/", views.ElectionListView.as_view(), name="liste"),
    path("creer/", views.ElectionCreateView.as_view(), name="creer"),
    path("importer/<int:pk>/", views.ImportEtudiantsView.as_view(), name="importer"),
    path("<int:pk>/etape/<str:statut>/", views.changer_etape, name="changer_etape"),
    path("<int:pk>/inscrire/", views.inscrire_etudiants, name="inscrire_etudiants"),
]
