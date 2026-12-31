from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


class Candidature(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        SOUMISE = "soumise", "Soumise"
        VALIDEE = "validee", "Validée"
        REFUSEE = "refusee", "Refusée"

    election = models.ForeignKey(
        "elections.Election",
        on_delete=models.CASCADE,
        related_name="candidatures",
    )
    nom_liste = models.CharField(max_length=100)
    slogan = models.CharField(max_length=200, blank=True)
    logo = models.ImageField(upload_to="logos/", blank=True)
    directeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="candidatures",
        limit_choices_to={"role": "directeur"},
    )
    statut = models.CharField(
        max_length=10, choices=Statut.choices, default=Statut.BROUILLON
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["election", "nom_liste"], name="liste_unique_par_election"
            ),
            models.UniqueConstraint(
                fields=["election", "directeur"], name="un_directeur_une_liste"
            ),
        ]

    def __str__(self):
        return f"{self.nom_liste} ({self.election})"


class MembreListe(models.Model):
    candidature = models.ForeignKey(
        Candidature, on_delete=models.CASCADE, related_name="membres"
    )
    nom = models.CharField(max_length=100)
    poste = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.nom} ({self.candidature.nom_liste})"


class Programme(models.Model):
    class Validation(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        SOUMIS = "soumis", "Soumis"
        VALIDE = "valide", "Validé"
        A_CORRIGER = "a_corriger", "À corriger"

    candidature = models.OneToOneField(
        Candidature,
        on_delete=models.CASCADE,
        related_name="programme",
    )
    resume = models.TextField(blank=True)
    axes = models.TextField(blank=True)
    document_pdf = models.FileField(
        upload_to="programmes/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    statut_validation = models.CharField(
        max_length=12, choices=Validation.choices, default=Validation.BROUILLON
    )
    commentaire_admin = models.TextField(blank=True)

    def __str__(self):
        return f"Programme de {self.candidature.nom_liste}"