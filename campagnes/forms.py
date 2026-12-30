from django import forms

from .models import Candidature


class CandidatureForm(forms.ModelForm):
    class Meta:
        model = Candidature
        fields = ["nom_liste", "slogan", "logo"]
        labels = {
            "nom_liste": "Nom de la liste",
            "slogan": "Slogan",
            "logo": "Logo",
        }