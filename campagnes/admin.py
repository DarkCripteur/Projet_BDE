from django.contrib import admin

from .models import Candidature, MembreListe, Programme


class MembreInline(admin.TabularInline):
    model = MembreListe
    extra = 1


@admin.register(Candidature)
class CandidatureAdmin(admin.ModelAdmin):
    list_display = ("nom_liste", "election", "directeur", "statut")
    list_filter = ("statut", "election")
    inlines = [MembreInline]


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("candidature", "statut_validation")
    list_filter = ("statut_validation",)