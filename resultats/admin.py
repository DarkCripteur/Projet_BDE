"""Publications des resultats dans l'admin."""

from django.contrib import admin

from .models import PublicationResultat


@admin.register(PublicationResultat)
class PublicationResultatAdmin(admin.ModelAdmin):
    """Page « Resultats publies » de l'admin."""

    list_display = (
        "election",
        "publie_par",
        "date_publication",
    )

    list_filter = ("date_publication",)

    search_fields = (
        "election__titre",
        "publie_par__username",
    )

    readonly_fields = (
        "election",
        "publie_par",
        "date_publication",
    )
