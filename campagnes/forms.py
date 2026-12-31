"""Formulaires du directeur de campagne."""

from django import forms

from elections.models import Election

from .models import Candidature, MembreListe, Programme

LOGO_MAXIMUM = 2 * 1024 * 1024
PDF_MAXIMUM = 10 * 1024 * 1024


class CandidatureForm(forms.ModelForm):
    """Fiche de la liste : nom, slogan et logo."""

    class Meta:
        model = Candidature
        fields = ["nom_liste", "slogan", "logo"]
        labels = {
            "nom_liste": "Nom de la liste",
            "slogan": "Slogan",
            "logo": "Logo",
        }
        help_texts = {"logo": "Image PNG ou JPG, 2 Mo au maximum."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slogan"].required = True

    def clean_nom_liste(self):
        """Deux listes d'une election ne portent pas le meme nom."""
        nom = self.cleaned_data["nom_liste"]
        voisines = Candidature.objects.filter(election=self.instance.election_id)
        if voisines.filter(nom_liste__iexact=nom).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Une autre liste porte deja ce nom.")
        return nom

    def clean_logo(self):
        """Verifie le format et la taille du logo."""
        logo = self.cleaned_data["logo"]
        if "logo" in self.changed_data and logo:
            if logo.image.format not in ("PNG", "JPEG"):
                raise forms.ValidationError("Choisissez une image PNG ou JPG.")
            if logo.size > LOGO_MAXIMUM:
                raise forms.ValidationError("Le logo ne doit pas depasser 2 Mo.")
        return logo


class NouvelleCandidatureForm(forms.ModelForm):
    """Enregistrement d'une liste par l'administrateur."""

    class Meta:
        model = Candidature
        fields = ["election", "nom_liste", "directeur"]
        labels = {
            "election": "Election",
            "nom_liste": "Nom de la liste",
            "directeur": "Directeur de campagne",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["election"].queryset = Election.objects.filter(
            statut__in=[Election.Statut.PREPARATION, Election.Statut.CAMPAGNE]
        )

    def clean(self):
        """Deux listes d'une election ne portent pas le meme nom."""
        donnees = super().clean()
        election, nom = donnees.get("election"), donnees.get("nom_liste")
        if election and nom and election.candidatures.filter(nom_liste__iexact=nom).exists():
            self.add_error("nom_liste", "Une autre liste porte deja ce nom.")
        return donnees


class MembreForm(forms.ModelForm):
    """Ajout ou modification d'un membre."""

    class Meta:
        model = MembreListe
        fields = ["nom_complet", "matricule", "fonction"]
        help_texts = {"fonction": "Par exemple : president, tresorier, porte-parole."}

    def clean_matricule(self):
        """Un matricule apparait une seule fois dans la liste."""
        matricule = self.cleaned_data["matricule"]
        membres = MembreListe.objects.filter(
            candidature=self.instance.candidature_id, matricule__iexact=matricule
        )
        if membres.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ce matricule est deja dans la liste.")
        return matricule


class ProgrammeForm(forms.ModelForm):
    """Programme electoral : resume, axes et PDF."""

    class Meta:
        model = Programme
        fields = ["resume", "axes", "document_pdf"]
        labels = {
            "resume": "Resume",
            "axes": "Axes du programme",
            "document_pdf": "Document PDF",
        }
        help_texts = {
            "resume": "Presentez votre vision en quelques phrases.",
            "axes": "Un engagement par ligne.",
            "document_pdf": "Facultatif, 10 Mo au maximum.",
        }

    def clean_document_pdf(self):
        """Verifie la taille et le contenu du PDF."""
        document = self.cleaned_data["document_pdf"]
        if "document_pdf" in self.changed_data and document:
            if document.size > PDF_MAXIMUM:
                raise forms.ValidationError("Le document ne doit pas depasser 10 Mo.")
            # L'extension ne suffit pas : on verifie aussi le debut du fichier.
            debut = document.read(5)
            document.seek(0)
            if debut != b"%PDF-":
                raise forms.ValidationError("Ce fichier n'est pas un PDF.")
        return document
