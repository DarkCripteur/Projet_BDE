from django import forms

from .models import Candidature, Programme


class CandidatureForm(forms.ModelForm):
    class Meta:
        model = Candidature
        fields = ["nom_liste", "slogan", "logo"]
        labels = {
            "nom_liste": "Nom de la liste",
            "slogan": "Slogan",
            "logo": "Logo",
        }


class NouvelleCandidatureForm(forms.ModelForm):
    class Meta:
        model = Candidature
        fields = ["election", "nom_liste", "directeur"]
        labels = {
            "election": "Élection",
            "nom_liste": "Nom de la liste",
            "directeur": "Directeur de campagne",
        }


class ProgrammeForm(forms.ModelForm):
    class Meta:
        model = Programme
        fields = ["resume", "axes", "document_pdf"]
        labels = {
            "resume": "Résumé",
            "axes": "Axes du programme",
            "document_pdf": "Document PDF",
        }
        widgets = {
            "resume": forms.Textarea(attrs={"rows": 4}),
            "axes": forms.Textarea(attrs={"rows": 6}),
        }