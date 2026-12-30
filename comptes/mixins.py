"""Controle des roles, cote serveur, pour les classes et pour les fonctions."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied


class AdminRequisMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Reserve une page (classe) aux administrateurs."""

    def test_func(self):
        return self.request.user.est_admin


def _role_requis(propriete):
    """Visiteur : page de connexion. Connecte avec un autre role : erreur 403."""

    def decorateur(vue):
        @login_required
        @wraps(vue)
        def vue_protegee(request, *args, **kwargs):
            if not getattr(request.user, propriete):
                raise PermissionDenied
            return vue(request, *args, **kwargs)

        return vue_protegee

    return decorateur


admin_requis = _role_requis("est_admin")
directeur_requis = _role_requis("est_directeur")
