from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("BDE", {"fields": ("matricule", "filiere", "role")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("BDE", {"fields": ("matricule", "filiere", "role")}),)
    list_display = ("username", "matricule", "email", "role")