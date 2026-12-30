from django.urls import path

from . import views

app_name = "campagnes"

urlpatterns = [
    path("", views.liste_listes, name="liste"),
    path("<int:pk>/", views.fiche_liste, name="fiche"),
    path("<int:pk>/programme/", views.programme_liste, name="programme"),
]