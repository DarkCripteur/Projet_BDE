from django import forms

from .models import Election

CHAMPS_DATES = ["debut_campagne", "fin_campagne", "debut_vote", "fin_vote"]


class ElectionForm(forms.ModelForm):
    class Meta:
        model = Election
        fields = ["titre", "annee_universitaire"] + CHAMPS_DATES
        widgets = {
            c: forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")
            for c in CHAMPS_DATES
        }

    def clean(self):
        d = super().clean()
        dc, fc, dv, fv = (d.get(c) for c in CHAMPS_DATES)
        if dc and fc and fc <= dc:
            raise forms.ValidationError("La fin de la campagne doit être après son début.")
        if fc and dv and dv < fc:
            raise forms.ValidationError("Le vote ne peut pas commencer avant la fin de la campagne.")
        if dv and fv and fv <= dv:
            raise forms.ValidationError("La fin du vote doit être après son début.")
        return d


class ImportForm(forms.Form):
    fichier = forms.FileField(label="Fichier des étudiants (.csv ou .xlsx)")