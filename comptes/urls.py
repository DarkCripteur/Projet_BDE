"""Adresses qui commencent par /comptes/."""

from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "comptes"

urlpatterns = [
    path("connexion/", views.ConnexionView.as_view(), name="connexion"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="deconnexion"),
    path("profil/", views.profil, name="profil"),
    path("mot-de-passe/", views.MotDePasseView.as_view(), name="mot_de_passe"),
    # Mot de passe oublie : un lien a usage unique est envoye par e-mail.
    path(
        "mot-de-passe/oublie/",
        auth_views.PasswordResetView.as_view(
            template_name="comptes/oubli.html",
            email_template_name="comptes/oubli_email.txt",
            subject_template_name="comptes/oubli_objet.txt",
            success_url=reverse_lazy("comptes:oubli_envoye"),
        ),
        name="oubli",
    ),
    path(
        "mot-de-passe/oublie/envoye/",
        auth_views.PasswordResetDoneView.as_view(template_name="comptes/oubli_envoye.html"),
        name="oubli_envoye",
    ),
    path(
        "mot-de-passe/nouveau/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="comptes/oubli_nouveau.html",
            success_url=reverse_lazy("comptes:connexion"),
        ),
        name="oubli_nouveau",
    ),
]
