"""Tables des listes, membres, programmes et de l'historique."""

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


class Candidature(models.Model):
    """Une liste candidate a une election, avec son directeur."""

    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        SOUMISE = "soumise", "Soumise"
        VALIDEE = "validee", "Validee"
        REFUSEE = "refusee", "Refusee"

    election = models.ForeignKey(
        "elections.Election",
        on_delete=models.CASCADE,
        related_name="candidatures",
        verbose_name="election",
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
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.BROUILLON)

    class Meta:
        verbose_name = "liste candidate"
        verbose_name_plural = "listes candidates"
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

    @property
    def fiche_complete(self):
        """Vrai si le nom et le slogan sont remplis."""
        return bool(self.nom_liste and self.slogan)


class MembreListe(models.Model):
    """Un membre d'une liste candidate."""

    candidature = models.ForeignKey(
        Candidature,
        on_delete=models.CASCADE,
        related_name="membres",
    )
    nom_complet = models.CharField(max_length=150)
    matricule = models.CharField(max_length=20)
    fonction = models.CharField(max_length=100)

    class Meta:
        verbose_name = "membre de liste"
        verbose_name_plural = "membres de liste"
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["candidature", "matricule"],
                name="membre_unique_par_liste",
                violation_error_message="Ce matricule est deja dans la liste.",
            )
        ]

    def __str__(self):
        return f"{self.nom_complet}, {self.fonction}"


class Programme(models.Model):
    """Le programme electoral d'une liste."""

    class Validation(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        SOUMIS = "soumis", "Soumis"
        VALIDE = "valide", "Valide"
        A_CORRIGER = "a_corriger", "A corriger"

    candidature = models.OneToOneField(
        Candidature,
        on_delete=models.CASCADE,
        related_name="programme",
    )
    resume = models.TextField("resume", blank=True)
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

    class Meta:
        verbose_name = "programme"
        verbose_name_plural = "programmes"

    def __str__(self):
        return f"Programme de {self.candidature.nom_liste}"

    @property
    def est_complet(self):
        """Vrai si le resume et les axes sont remplis."""
        return bool(self.resume and self.axes)

    @property
    def est_public(self):
        """Un programme n'est visible qu'apres validation, sur une liste validee."""
        return (
            self.statut_validation == self.Validation.VALIDE
            and self.candidature.statut == Candidature.Statut.VALIDEE
        )

    def lisible_par(self, utilisateur):
        """Dit si cette personne a le droit de lire le programme."""
        if not utilisateur.is_authenticated:
            return False
        est_auteur = self.candidature.directeur_id == utilisateur.pk
        return self.est_public or est_auteur or utilisateur.est_admin


class SuiviDossier(models.Model):
    """Historique du dossier : ce que le directeur envoie, ce que l'administration repond."""

    class Etape(models.TextChoices):
        ENREGISTREMENT = "enregistrement", "Enregistrement"
        SOUMISSION = "soumission", "Dossier soumis"
        CORRECTION = "correction", "Corrections demandees"
        VALIDATION = "validation", "Validation"
        REFUS = "refus", "Refus"

    candidature = models.ForeignKey(
        Candidature,
        on_delete=models.CASCADE,
        related_name="suivi",
    )
    etape = models.CharField("etape", max_length=15, choices=Etape.choices)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "suivi de dossier"
        verbose_name_plural = "suivis de dossier"
        ordering = ["-date", "-pk"]

    def __str__(self):
        return f"{self.candidature.nom_liste} : {self.get_etape_display()}"
