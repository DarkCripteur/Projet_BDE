from django.db import models


class Bulletin(models.Model):
    election = models.ForeignKey("elections.Election", on_delete=models.CASCADE)
    # vide = vote blanc
    candidature = models.ForeignKey(
        "campagnes.Candidature", null=True, blank=True, on_delete=models.CASCADE
    )
    jour = models.DateField(auto_now_add=True)  # pas d'heure précise (anonymat)

    def __str__(self):
        return f"Bulletin {self.pk}"