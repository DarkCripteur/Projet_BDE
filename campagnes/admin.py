from django.contrib import admin

from .models import Candidature, Programme


@admin.register(Candidature)
class CandidatureAdmin(admin.ModelAdmin):
    list_display = ("nom_liste", "election", "directeur", "statut")
    list_filter = ("statut", "election")


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("candidature", "statut_validation")
    list_filter = ("statut_validation",)