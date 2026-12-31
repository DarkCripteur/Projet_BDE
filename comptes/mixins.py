"""Controle des roles, cote serveur, pour les classes et pour les fonctions."""

from functools import wraps

from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import Http404


class AdminRequisMixin(UserPassesTestMixin):
    """Reserve une page (classe) aux administrateurs."""

    def test_func(self):
        return getattr(self.request.user, "est_admin", False)

    def handle_no_permission(self):
        """Ne dit pas que la page existe."""
        raise Http404


def _role_requis(propriete):
    """Sans le bon role, la page repond 404, comme si elle n'existait pas."""

    def decorateur(vue):
        @wraps(vue)
        def vue_protegee(request, *args, **kwargs):
            if not getattr(request.user, propriete, False):
                raise Http404
            return vue(request, *args, **kwargs)

        return vue_protegee

    return decorateur


admin_requis = _role_requis("est_admin")
directeur_requis = _role_requis("est_directeur")
