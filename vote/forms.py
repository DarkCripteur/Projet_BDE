"""Formulaire du bulletin de vote."""

from django import forms

VOTE_BLANC = "blanc"


class BulletinForm(forms.Form):
    """Une seule option : une liste validee de l'election, ou le vote blanc."""

    choix = forms.ChoiceField(
        error_messages={
            "required": "Choisissez une liste ou le vote blanc.",
            "invalid_choice": "Ce choix n'existe pas pour cette election.",
        }
    )

    def __init__(self, *args, candidatures, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["choix"].choices = [
            *((str(candidature.pk), candidature.nom_liste) for candidature in candidatures),
            (VOTE_BLANC, "Vote blanc"),
        ]

    @property
    def nom_du_choix(self):
        """Nom de la liste choisie, a relire avant de confirmer."""
        return dict(self.fields["choix"].choices)[self.cleaned_data["choix"]]

    @property
    def candidature_id(self):
        """Numero de la liste choisie, ou rien pour un vote blanc."""
        choix = self.cleaned_data["choix"]
        return None if choix == VOTE_BLANC else int(choix)
