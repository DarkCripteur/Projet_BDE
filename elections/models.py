from django.conf import settings
from django.db import models


class Election(models.Model):
    class Statut(models.TextChoices):
        PREPARATION = "preparation", "En préparation"
        CAMPAGNE = "campagne", "Campagne en cours"
        VOTE_OUVERT = "vote_ouvert", "Vote ouvert"
        CLOTURE = "cloture", "Vote clôturé"
        PUBLIE = "publie", "Résultats publiés"

    titre = models.CharField(max_length=200)
    annee_universitaire = models.CharField(max_length=9)  # ex. 2026-2027
    debut_campagne = models.DateTimeField()
    fin_campagne = models.DateTimeField()
    debut_vote = models.DateTimeField()
    fin_vote = models.DateTimeField()
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PREPARATION)

    def __str__(self):
        return f"{self.titre} ({self.annee_universitaire})"


class InscriptionElectorale(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name="inscriptions")
    electeur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inscriptions")
    a_vote = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["election", "electeur"], name="inscription_unique"),
        ]

    def __str__(self):
        return f"{self.electeur} - {self.election}"