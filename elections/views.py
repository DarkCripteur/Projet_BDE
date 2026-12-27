# Application "elections" - responsable : Samir
# Les vues seront ajoutees ici.
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from comptes.mixins import AdminRequisMixin

from .forms import ElectionForm
from .models import Election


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