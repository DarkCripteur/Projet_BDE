"""Tableau de bord etudiant et actions sur une election."""

from zipfile import BadZipFile

from django.contrib import admin, messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.functional import cached_property
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, FormView, ListView

from comptes.mixins import AdminRequisMixin, admin_requis

from . import services
from .forms import ElectionForm, ImportForm
from .importation import importer_etudiants
from .models import Election

FICHE_ADMIN = "admin:elections_election_change"


@login_required
def accueil(request):
    """Tableau de bord de l'etudiant."""
    election = services.election_du_moment()
    inscription = election and election.inscriptions.filter(electeur=request.user).first()
    return render(
        request, "elections/accueil.html", {"election": election, "inscription": inscription}
    )


@admin_requis
@require_POST
def changer_etape(request, pk, statut):
    """Fait avancer l'election (campagne, vote, cloture)."""
    get_object_or_404(Election, pk=pk)
    try:
        election = services.avancer(pk, statut)
    except services.EtapeImpossible as erreur:
        messages.error(request, str(erreur))
    else:
        messages.success(request, f"Nouveau statut : {election.get_statut_display()}.")
    return redirect(FICHE_ADMIN, pk)


@admin_requis
@require_POST
def inscrire_etudiants(request, pk):
    """Inscrit tous les etudiants sur la liste electorale."""
    election = get_object_or_404(Election, pk=pk)
    if election.est_depouillable:
        messages.error(request, "Le vote est cloture : la liste electorale ne change plus.")
    else:
        nombre = services.inscrire_tous_les_etudiants(election)
        messages.success(request, f"{nombre} etudiant(s) ajoute(s) a la liste electorale.")
    return redirect(FICHE_ADMIN, pk)


class ElectionListView(AdminRequisMixin, ListView):
    """Liste de toutes les elections."""

    model = Election
    template_name = "elections/liste.html"
    context_object_name = "elections"
    ordering = ["-debut_vote"]

    def get_context_data(self, **kwargs):
        """Donnees de la page, avec le menu de l'admin."""
        return super().get_context_data(
            **admin.site.each_context(self.request), title="Elections", **kwargs
        )


class ElectionCreateView(AdminRequisMixin, CreateView):
    """Creation d'une election et de son calendrier."""

    model = Election
    form_class = ElectionForm
    template_name = "elections/formulaire.html"
    success_url = reverse_lazy("elections:liste")

    def get_context_data(self, **kwargs):
        """Donnees de la page, avec le menu de l'admin."""
        return super().get_context_data(
            **admin.site.each_context(self.request), title="Nouvelle election", **kwargs
        )

    def form_valid(self, form):
        """Enregistre l'election."""
        messages.success(self.request, "Election creee.")
        return super().form_valid(form)


class ImportEtudiantsView(AdminRequisMixin, FormView):
    """Page d'import des etudiants (CSV ou Excel)."""

    form_class = ImportForm
    template_name = "elections/importer.html"

    @cached_property
    def election(self):
        """Election indiquee dans l'adresse."""
        return get_object_or_404(Election, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        """Donnees de la page, avec le menu de l'admin."""
        return super().get_context_data(
            **admin.site.each_context(self.request),
            title="Importer des etudiants",
            election=self.election,
            **kwargs,
        )

    def form_valid(self, form):
        """Importe le fichier et affiche le bilan."""
        if self.election.est_depouillable:
            form.add_error(None, "Le vote est cloture : la liste electorale ne change plus.")
            return self.form_invalid(form)
        try:
            bilan = importer_etudiants(form.cleaned_data["fichier"], self.election)
        except BadZipFile:
            form.add_error("fichier", "Ce fichier Excel est illisible ou abime.")
            return self.form_invalid(form)
        except ValueError as erreur:
            form.add_error("fichier", str(erreur))
            return self.form_invalid(form)
        return self.render_to_response(self.get_context_data(form=ImportForm(), bilan=bilan))
