"""Table des bulletins anonymes."""

import uuid

from django.core.exceptions import ValidationError
from django.db import models


class Bulletin(models.Model):
    """
    Un vote, sans aucun lien vers l'electeur.

    Ni date ni numero d'ordre : ils permettraient de deviner qui a vote quoi
    en les comparant aux heures de connexion.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.ForeignKey(
        "elections.Election",
        on_delete=models.PROTECT,
        related_name="bulletins",
    )
    candidature = models.ForeignKey(
        "campagnes.Candidature",
        on_delete=models.PROTECT,
        related_name="bulletins",
        null=True,
        blank=True,
    )
    vote_blanc = models.BooleanField(default=False)

    def __str__(self):
        return f"Bulletin de l'election {self.election_id}"

    def clean(self):
        """Un bulletin est soit pour une liste, soit blanc."""
        super().clean()
        if self.vote_blanc and self.candidature_id is not None:
            raise ValidationError("Un vote blanc ne doit pas designer de candidature.")
        if not self.vote_blanc and self.candidature_id is None:
            raise ValidationError("Un vote exprime doit designer une candidature.")
        if self.candidature_id and self.candidature.election_id != self.election_id:
            raise ValidationError("La candidature doit appartenir a cette election.")

    def save(self, *args, **kwargs):
        """Verifie le bulletin avant de l'enregistrer."""
        self.full_clean()
        super().save(*args, **kwargs)
