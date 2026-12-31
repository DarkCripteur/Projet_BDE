"""Pages de connexion, de profil et de mot de passe."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView, PasswordResetView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from config.securite import A_CHANGER, Limite, adresse_ip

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
        utilisateur = form.get_user()
        # Sans « Se souvenir de moi », la session s'arrete avec le navigateur.
        # Pour un administrateur, c'est toujours le cas.
        if utilisateur.est_admin or not form.cleaned_data["se_souvenir"]:
            self.request.session.set_expiry(0)

        # Les comptes importes demarrent avec le matricule comme mot de passe.
        if utilisateur.matricule and form.cleaned_data["password"] == utilisateur.matricule:
            self.request.session[A_CHANGER] = True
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

    def form_valid(self, form):
        """Le nouveau mot de passe ouvre le reste du site."""
        self.request.session.pop(A_CHANGER, None)
        return super().form_valid(form)


class OubliView(PasswordResetView):
    """Demande d'un nouveau mot de passe, avec un nombre d'envois limite."""

    template_name = "comptes/oubli.html"
    email_template_name = "comptes/oubli_email.txt"
    subject_template_name = "comptes/oubli_objet.txt"
    success_url = reverse_lazy("comptes:oubli_envoye")

    def form_valid(self, form):
        """Au-dela de la limite, rien ne part et la reponse reste la meme."""
        limites = [
            Limite("oubli par e-mail", form.cleaned_data["email"].lower(), 3),
            Limite("oubli par adresse", adresse_ip(self.request), 20),
        ]
        if any(limite.atteinte for limite in limites):
            return redirect(self.success_url)
        for limite in limites:
            limite.compter()
        return super().form_valid(form)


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
