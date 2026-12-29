# Application "elections" - responsable : Samir
# Les vues seront ajoutees ici.
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from comptes.mixins import AdminRequisMixin

from .forms import ElectionForm
from .models import Election



from zipfile import BadZipFile

from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property
from django.views.generic import FormView

from .forms import ImportForm
from .importation import importer_etudiants



class ElectionListView(AdminRequisMixin, ListView):
    model = Election
    template_name = "elections/liste.html"
    context_object_name = "elections"
    ordering = ["-debut_vote"]


class ElectionCreateView(AdminRequisMixin, CreateView):
    model = Election
    form_class = ElectionForm
    template_name = "elections/formulaire.html"
    success_url = reverse_lazy("elections:liste")

    def form_valid(self, form):
        messages.success(self.request, "Élection créée.")
        return super().form_valid(form)


class ImportEtudiantsView(AdminRequisMixin, FormView):
    form_class = ImportForm
    template_name = "elections/importer.html"

    @cached_property
    def election(self):
        return get_object_or_404(Election, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["election"] = self.election
        return ctx

    def form_valid(self, form):
        try:
            bilan = importer_etudiants(form.cleaned_data["fichier"], self.election)
        except (ValueError, UnicodeDecodeError, BadZipFile) as e:
            form.add_error("fichier", str(e) or "Fichier illisible.")
            return self.form_invalid(form)
        return self.render_to_response(self.get_context_data(form=ImportForm(), bilan=bilan))