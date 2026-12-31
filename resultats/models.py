"""Table des publications de resultats."""

from django.conf import settings
from django.db import models


class PublicationResultat(models.Model):
    """Qui a publie les resultats d'une election, et quand."""

    election = models.OneToOneField(
        "elections.Election",
        on_delete=models.CASCADE,
        related_name="publication_resultats",
        verbose_name="election",
    )
    publie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="publications_resultats",
    )
    date_publication = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField(blank=True)

    class Meta:
        ordering = ("-date_publication",)
        verbose_name = "Publication des resultats"
        verbose_name_plural = "Publications des resultats"

    def __str__(self):
        return f"Resultats publies : {self.election}"
