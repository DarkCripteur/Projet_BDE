"""Pages de connexion, de profil et de mot de passe."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import ConnexionForm, ProfilForm
from .navigation import page_d_accueil


class ConnexionView(LoginView):
    """Page de connexion, commune a tous les roles."""

    template_name = "comptes/login.html"
    authentication_form = ConnexionForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        """Apres la connexion, chacun va dans son espace."""
        return page_d_accueil(self.request.user)

    def form_valid(self, form):
        """Connecte la personne et verifie son mot de passe de depart."""
        reponse = super().form_valid(form)
        # Sans « Se souvenir de moi », la session s'arrete avec le navigateur.
        if not form.cleaned_data["se_souvenir"]:
            self.request.session.set_expiry(0)

        # Les comptes importes demarrent avec le matricule comme mot de passe.
        utilisateur = form.get_user()
        if utilisateur.matricule and form.cleaned_data["password"] == utilisateur.matricule:
            messages.warning(
                self.request,
                "Votre mot de passe est encore votre matricule. "
                "Choisissez-en un nouveau pour proteger votre vote.",
            )
            return redirect("comptes:mot_de_passe")
        return reponse


class MotDePasseView(SuccessMessageMixin, PasswordChangeView):
    """Page pour changer son mot de passe."""

    template_name = "comptes/mot_de_passe.html"
    success_url = reverse_lazy("comptes:profil")
    success_message = "Votre mot de passe a ete modifie."


@login_required
def profil(request):
    """Page « Mon profil » : informations et participations."""
    if request.method == "POST":
        form = ProfilForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre profil a ete mis a jour.")
            return redirect("comptes:profil")
        request.user.refresh_from_db()
    else:
        form = ProfilForm(instance=request.user)

    inscriptions = request.user.inscriptions.select_related("election").order_by(
        "-election__debut_vote"
    )
    return render(request, "comptes/profil.html", {"form": form, "inscriptions": inscriptions})
