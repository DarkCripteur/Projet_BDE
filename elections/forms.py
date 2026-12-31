"""Formulaires de l'election et de l'import."""

import re

from django import forms

from .models import Election

IMPORT_MAXIMUM = 5 * 1024 * 1024

CHAMPS_DATES = ["debut_campagne", "fin_campagne", "debut_vote", "fin_vote"]


class ElectionForm(forms.ModelForm):
    """Creation et modification d'une election."""

    class Meta:
        model = Election
        fields = ["titre", "annee_universitaire", *CHAMPS_DATES]
        labels = {
            "annee_universitaire": "Annee universitaire",
            "debut_campagne": "Debut de la campagne",
            "fin_campagne": "Fin de la campagne",
            "debut_vote": "Debut du vote",
            "fin_vote": "Fin du vote",
        }
        help_texts = {"annee_universitaire": "Au format 2026-2027."}
        widgets = {
            champ: forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
            for champ in CHAMPS_DATES
        }

    def clean_annee_universitaire(self):
        """Verifie le format 2026-2027."""
        annee = self.cleaned_data["annee_universitaire"]
        format_valide = re.fullmatch(r"(\d{4})-(\d{4})", annee)
        if not format_valide or int(format_valide[2]) != int(format_valide[1]) + 1:
            raise forms.ValidationError("Ecrivez deux annees qui se suivent, comme 2026-2027.")
        return annee

    def clean(self):
        """Verifie que les dates se suivent."""
        donnees = super().clean()
        debut_campagne, fin_campagne, debut_vote, fin_vote = (
            donnees.get(champ) for champ in CHAMPS_DATES
        )
        if debut_campagne and fin_campagne and fin_campagne <= debut_campagne:
            self.add_error("fin_campagne", "La fin de la campagne doit etre apres son debut.")
        if fin_campagne and debut_vote and debut_vote < fin_campagne:
            self.add_error(
                "debut_vote", "Le vote ne peut pas commencer avant la fin de la campagne."
            )
        if debut_vote and fin_vote and fin_vote <= debut_vote:
            self.add_error("fin_vote", "La fin du vote doit etre apres son debut.")
        return donnees


class ImportForm(forms.Form):
    """Choix du fichier des etudiants."""

    fichier = forms.FileField(
        label="Fichier des etudiants",
        help_text="Colonnes attendues : matricule, nom, prenom, e-mail, filiere. "
        "Seuls le matricule et le nom sont obligatoires.",
        widget=forms.ClearableFileInput(attrs={"accept": ".csv,.xlsx,.xlsm"}),
    )

    def clean_fichier(self):
        """Refuse un fichier trop lourd avant de le lire."""
        fichier = self.cleaned_data["fichier"]
        if fichier.size > IMPORT_MAXIMUM:
            raise forms.ValidationError("Le fichier ne doit pas depasser 5 Mo.")
        return fichier
