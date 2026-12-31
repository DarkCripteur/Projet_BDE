from django.urls import path

from . import views

app_name = "campagnes"

urlpatterns = [
    path("", views.liste_listes, name="liste"),
    path("ma-liste/", views.ma_liste, name="ma_liste"),
    path("ma-liste/programme/", views.mon_programme, name="mon_programme"),
    path("admin/nouvelle/", views.nouvelle_liste, name="nouvelle_liste"),
    path("admin/validation/", views.validation, name="validation"),
    path("<int:pk>/", views.fiche_liste, name="fiche"),
    path("<int:pk>/programme/", views.programme_liste, name="programme"),
]