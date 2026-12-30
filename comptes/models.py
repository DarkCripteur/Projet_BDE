"""Table des utilisateurs et de leurs roles."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    """Compte d'une personne, avec son role."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur"
        DIRECTEUR = "directeur", "Directeur de campagne"
        ETUDIANT = "etudiant", "Etudiant"

    matricule = models.CharField(max_length=20, unique=True, null=True, blank=True)
    filiere = models.CharField("filiere", max_length=100, blank=True)
    role = models.CharField("role", max_length=20, choices=Role.choices, default=Role.ETUDIANT)

    def __str__(self):
        return f"{self.nom_affiche} ({self.get_role_display()})"

    def save(self, *args, **kwargs):
        """Le role Administrateur ouvre l'admin de Django, et « createsuperuser » donne ce role."""
        if self._state.adding and self.is_superuser:
            self.role = self.Role.ADMIN
        if self.role == self.Role.ADMIN:
            self.is_staff = self.is_superuser = True
        super().save(*args, **kwargs)

    @property
    def nom_affiche(self):
        """Prenom et nom, ou l'identifiant s'ils manquent."""
        return self.get_full_name() or self.username

    @property
    def initiales(self):
        """Deux lettres pour la pastille du menu."""
        mots = self.nom_affiche.split()
        return "".join(mot[0] for mot in mots[:2]).upper()

    @property
    def est_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def est_directeur(self):
        return self.role == self.Role.DIRECTEUR and not self.is_superuser

    @property
    def est_etudiant(self):
        return self.role == self.Role.ETUDIANT and not self.is_superuser
