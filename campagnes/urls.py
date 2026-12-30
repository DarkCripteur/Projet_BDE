from django.urls import path

from . import views

app_name = "campagnes"

urlpatterns = [
    path("", views.liste_listes, name="liste"),
]