from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur"
        DIRECTEUR = "directeur", "Directeur de campagne"
        ETUDIANT = "etudiant", "Étudiant"

    matricule = models.CharField(max_length=20, unique=True, null=True, blank=True)
    filiere = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ETUDIANT)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"