"""L'espace administrateur : l'admin de Django, aux couleurs de BDE-Vote."""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.urls import reverse


class AdministrationBDE(admin.AdminSite):
    """L'admin de Django avec notre tableau de bord."""

    site_title = "Administration BDE-Vote"
    site_header = "BDE-Vote"
    index_title = "Tableau de bord"

    def login(self, request, extra_context=None):
        """Une seule page de connexion pour tout le site."""
        if request.user.is_authenticated:
            raise PermissionDenied
        suite = request.GET.get("next", reverse("admin:index"))
        return redirect_to_login(suite, reverse("comptes:connexion"))

    def index(self, request, extra_context=None):
        """Tableau de bord, avec les chiffres du site."""
        return super().index(request, {**self.chiffres(), **(extra_context or {})})

    def chiffres(self):
        """Tout vient de la base, au moment ou la page s'affiche."""
        # Imports ici : l'admin est charge avant les modeles des applications.
        from campagnes.models import Candidature, Programme
        from elections.models import Election
        from elections.services import election_du_moment, participation

        Utilisateur = get_user_model()
        etudiants = Utilisateur.objects.filter(role=Utilisateur.Role.ETUDIANT)
        elections = list(Election.objects.order_by("-debut_vote")[:6])
        en_cours = election_du_moment() or (elections[0] if elections else None)
        filieres = (
            etudiants.exclude(filiere="")
            .values("filiere")
            .annotate(nombre=Count("pk"))
            .order_by("-nombre")[:8]
        )
        return {
            "en_cours": en_cours,
            "participation": participation(en_cours) if en_cours else None,
            "elections": elections,
            "nb_etudiants": etudiants.count(),
            "nb_directeurs": Utilisateur.objects.filter(role=Utilisateur.Role.DIRECTEUR).count(),
            "nb_elections": Election.objects.count(),
            "nb_listes": Candidature.objects.count(),
            "listes_a_valider": Candidature.objects.filter(
                statut=Candidature.Statut.SOUMISE
            ).select_related("election", "directeur"),
            "programmes_a_valider": Programme.objects.filter(
                statut_validation=Programme.Validation.SOUMIS
            ).select_related("candidature__election"),
            "taux_par_election": _barres(
                [(e.annee_universitaire, participation(e)["taux"]) for e in reversed(elections)],
                maximum=100,
            ),
            "etudiants_par_filiere": _barres([(f["filiere"], f["nombre"]) for f in filieres]),
        }


def _barres(lignes, maximum=None):
    """Prepare un graphique en barres : nom, valeur et largeur de chaque barre."""
    maximum = maximum or max((valeur for _, valeur in lignes), default=1)
    return [
        {"nom": nom, "valeur": valeur, "largeur": f"{valeur / maximum * 100:.1f}%"}
        for nom, valeur in lignes
    ]


class SansSuppressionGroupee:
    """Retire « Supprimer la selection », qui contourne les verifications fiche par fiche."""

    def get_actions(self, request):
        """Actions proposees dans les listes de l'admin."""
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions
