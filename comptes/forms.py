"""Formulaires de connexion, de profil et de compte."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UserChangeForm

from config.securite import limites_de_connexion

from .models import Utilisateur


class ConnexionForm(AuthenticationForm):
    """Formulaire de connexion, avec « Se souvenir de moi »."""

    se_souvenir = forms.BooleanField(label="Se souvenir de moi", required=False)

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Identifiant ou mot de passe incorrect. Verifiez votre saisie.",
        "trop_d_essais": "Trop d'essais. Reessayez dans 15 minutes.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Matricule, identifiant ou e-mail"

    def clean(self):
        """Refuse les essais trop nombreux, meme avec le bon mot de passe."""
        identifiant = self.cleaned_data.get("username", "")
        limites = limites_de_connexion(self.request, identifiant)
        if any(limite.atteinte for limite in limites):
            raise forms.ValidationError(self.error_messages["trop_d_essais"])
        try:
            donnees = super().clean()
        except forms.ValidationError:
            for limite in limites:
                limite.compter()
            raise
        limites[0].effacer()
        return donnees


class EmailUniqueMixin:
    """L'adresse e-mail sert a se connecter : deux comptes ne peuvent pas la partager."""

    def clean_email(self):
        """Refuse une adresse deja utilisee."""
        email = self.cleaned_data["email"]
        autres = Utilisateur.objects.exclude(pk=self.instance.pk)
        if email and autres.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un autre compte utilise deja cette adresse.")
        return email


class ProfilForm(EmailUniqueMixin, forms.ModelForm):
    """Formulaire de la page « Mon profil »."""

    class Meta:
        model = Utilisateur
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Prenom", "last_name": "Nom", "email": "Adresse e-mail"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # L'identite d'un electeur vient de la liste fournie par l'administration.
        if self.instance.est_etudiant:
            self.fields["first_name"].disabled = True
            self.fields["last_name"].disabled = True


class CreationCompteForm(EmailUniqueMixin, BaseUserCreationForm):
    """Creation d'un compte dans l'admin : le matricule devient l'identifiant."""

    class Meta:
        model = Utilisateur
        fields = ["matricule", "first_name", "last_name", "email", "filiere", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nom in ("matricule", "last_name"):
            self.fields[nom].required = True

    def clean_matricule(self):
        """Refuse un matricule deja utilise."""
        matricule = self.cleaned_data["matricule"]
        if Utilisateur.objects.filter(username=matricule).exists():
            raise forms.ValidationError("Un compte utilise deja ce matricule.")
        return matricule

    def save(self, commit=True):
        """Enregistre le matricule comme identifiant."""
        self.instance.username = self.cleaned_data["matricule"]
        return super().save(commit)


class ModificationCompteForm(EmailUniqueMixin, UserChangeForm):
    """Modification d'un compte dans l'admin."""

    pass
