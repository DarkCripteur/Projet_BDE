"""Adresses qui commencent par /resultats/."""

from django.urls import path

from . import views

app_name = "resultats"

urlpatterns = [
    path("", views.liste_resultats, name="liste"),
    path("<int:election_id>/", views.resultats_publics, name="publics"),
    path("admin/<int:election_id>/", views.administration_resultats, name="administration"),
    path("admin/<int:election_id>/publier/", views.publier_resultats, name="publier"),
    path("admin/<int:election_id>/export/", views.exporter_resultats, name="exporter"),
]
