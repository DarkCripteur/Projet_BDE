"""Verification de l'identifiant a la connexion."""

from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

from .models import Utilisateur


class MatriculeOuEmailBackend(ModelBackend):
    """Accepte le nom d'utilisateur, le matricule ou l'e-mail, en majuscules ou non."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        """Retrouve le compte, puis Django verifie le mot de passe."""
        if username and not Utilisateur.objects.filter(username=username).exists():
            comptes = Utilisateur.objects.filter(
                Q(username__iexact=username)
                | Q(matricule__iexact=username)
                | Q(email__iexact=username)
            )[:2]
            # Un identifiant partage par deux comptes ne designe personne.
            if len(comptes) == 1:
                username = comptes[0].username
        return super().authenticate(request, username=username, password=password, **kwargs)
