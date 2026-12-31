"""Tables des elections et de la liste electorale."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Election(models.Model):
    """Une election : son calendrier et son etape."""

    class Statut(models.TextChoices):
        PREPARATION = "preparation", "En preparation"
        CAMPAGNE = "campagne", "Campagne en cours"
        VOTE_OUVERT = "vote_ouvert", "Vote ouvert"
        CLOTURE = "cloture", "Vote cloture"
        PUBLIE = "publie", "Resultats publies"

    titre = models.CharField(max_length=200)
    annee_universitaire = models.CharField("annee universitaire", max_length=9)

    debut_campagne = models.DateTimeField("debut de la campagne")
    fin_campagne = models.DateTimeField("fin de la campagne")
    debut_vote = models.DateTimeField("debut du vote")
    fin_vote = models.DateTimeField("fin du vote")

    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.PREPARATION,
    )

    class Meta:
        verbose_name = "election"
        verbose_name_plural = "elections"

    def __str__(self):
        return f"{self.titre} ({self.annee_universitaire})"

    @property
    def dans_la_plage_de_vote(self):
        """Vrai entre le debut et la fin du vote."""
        return self.debut_vote <= timezone.now() <= self.fin_vote

    @property
    def vote_possible(self):
        """Regle R3 : vote ouvert par l'administrateur ET horaire respecte."""
        return self.statut == self.Statut.VOTE_OUVERT and self.dans_la_plage_de_vote

    @property
    def est_modifiable(self):
        """Le calendrier est fige des l'ouverture du vote."""
        return self.statut in (self.Statut.PREPARATION, self.Statut.CAMPAGNE)

    @property
    def est_depouillable(self):
        """Regle R6 : aucun chiffre avant la cloture."""
        return self.statut in (self.Statut.CLOTURE, self.Statut.PUBLIE)


class InscriptionElectorale(models.Model):
    """Un etudiant inscrit sur la liste electorale d'une election."""

    election = models.ForeignKey(
        Election,
        on_delete=models.CASCADE,
        related_name="inscriptions",
        verbose_name="election",
    )

    electeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="inscriptions",
    )

    a_vote = models.BooleanField(default=False)

    class Meta:
        verbose_name = "inscription electorale"
        verbose_name_plural = "liste electorale"
        constraints = [
            models.UniqueConstraint(
                fields=["election", "electeur"],
                name="inscription_unique",
            )
        ]

    def __str__(self):
        return f"{self.electeur} - {self.election}"

    @property
    def reference(self):
        """Numero de participation. Il designe l'inscription, jamais le bulletin."""
        return f"BDE-{self.election.annee_universitaire[-4:]}-{self.pk:04d}"
