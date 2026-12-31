"""Comptes utilisateurs dans l'admin."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from config.admin import SansSuppressionGroupee

from .forms import CreationCompteForm, ModificationCompteForm
from .models import Utilisateur

# Les droits dependent du role : les groupes de Django ne servent pas ici.
admin.site.unregister(Group)


@admin.register(Utilisateur)
class UtilisateurAdmin(SansSuppressionGroupee, UserAdmin):
    """Page « Utilisateurs » de l'admin."""

    form = ModificationCompteForm
    add_form = CreationCompteForm
    list_display = ("matricule", "last_name", "first_name", "email", "filiere", "role", "is_active")
    list_display_links = ("matricule", "last_name")
    list_filter = ("role", "is_active", "filiere")
    search_fields = ("matricule", "username", "first_name", "last_name", "email")
    ordering = ("last_name", "first_name")
    filter_horizontal = ()
    readonly_fields = ("last_login", "date_joined")

    fieldsets = (
        ("Identite", {"fields": ("matricule", "first_name", "last_name", "email", "filiere")}),
        ("Acces", {"fields": ("username", "password", "role", "is_active")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        ("Identite", {"fields": ("matricule", "first_name", "last_name", "email", "filiere")}),
        ("Acces", {"fields": ("role", "password1", "password2")}),
    )

    def save_model(self, request, obj, form, change):
        """Enregistre le compte et ajuste ses droits."""
        # Quitter le role Administrateur retire aussi l'acces a l'admin.
        if obj.role != Utilisateur.Role.ADMIN:
            obj.is_staff = obj.is_superuser = False
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        """Un compte qui a vote ne se supprime pas."""
        # Effacer un votant fausserait la participation : on desactive son compte.
        if obj and obj.inscriptions.filter(a_vote=True).exists():
            return False
        return super().has_delete_permission(request, obj)
