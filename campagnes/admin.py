"""Listes candidates et programmes dans l'admin."""

from django import forms
from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html

from config.admin import SansSuppressionGroupee
from elections.models import Election

from .forms import CandidatureForm, ProgrammeForm
from .models import Candidature, MembreListe, Programme, SuiviDossier
from .services import noter

ELECTIONS_MODIFIABLES = [Election.Statut.PREPARATION, Election.Statut.CAMPAGNE]


class FigeApresOuverture(SansSuppressionGroupee):
    """Des l'ouverture du vote, les listes et les programmes se consultent sans se modifier."""

    change_form_template = "admin/campagnes/decision.html"

    def election_de(self, obj):
        """Election a laquelle appartient la fiche."""
        return obj.election

    def has_change_permission(self, request, obj=None):
        """Modification possible seulement avant l'ouverture du vote."""
        autorise = super().has_change_permission(request, obj)
        return autorise and (obj is None or self.election_de(obj).est_modifiable)

    def has_delete_permission(self, request, obj=None):
        """Suppression possible seulement avant l'ouverture du vote."""
        autorise = super().has_delete_permission(request, obj)
        return autorise and (obj is None or self.election_de(obj).est_modifiable)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        """Ajoute les boutons Valider et Refuser a la page."""
        if obj and self.has_change_permission(request, obj):
            context["decisions"] = self.decisions
        return super().render_change_form(request, context, add, change, form_url, obj)


class CandidatureAdminForm(CandidatureForm):
    """Fiche d'une liste dans l'admin, avec le motif du refus."""

    motif = forms.CharField(
        label="Motif du refus",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Obligatoire pour refuser. Le directeur le lira dans son espace.",
    )

    class Meta(CandidatureForm.Meta):
        fields = ["election", "directeur", "nom_liste", "slogan", "logo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "slogan" in self.fields:
            self.fields["slogan"].required = False

    def clean_nom_liste(self):
        """Verifie que le nom est libre dans l'election choisie."""
        if self.cleaned_data.get("election"):
            self.instance.election = self.cleaned_data["election"]
        return super().clean_nom_liste()

    def clean(self):
        """Un refus doit etre explique."""
        donnees = super().clean()
        if "_refuser" in self.data and not self.cleaned_data.get("motif"):
            self.add_error("motif", "Expliquez le refus au directeur de campagne.")
        return donnees


class MembreInline(admin.TabularInline):
    """Tableau des membres dans la fiche de la liste."""

    model = MembreListe
    extra = 0


class SuiviInline(admin.TabularInline):
    """Historique du dossier, en lecture seule."""

    model = SuiviDossier
    extra = 0
    can_delete = False
    fields = readonly_fields = ("date", "etape", "message")

    def has_add_permission(self, request, obj=None):
        """L'historique ne se remplit pas a la main."""
        return False


@admin.register(Candidature)
class CandidatureAdmin(FigeApresOuverture, admin.ModelAdmin):
    """Page « Listes candidates » de l'admin."""

    form = CandidatureAdminForm
    list_display = ("nom_liste", "election", "directeur", "statut", "programme")
    list_filter = ("statut", "election")
    list_select_related = ("election", "directeur", "programme")
    search_fields = ("nom_liste", "directeur__last_name", "directeur__matricule")
    readonly_fields = ("statut", "lien_programme")
    actions = ["valider"]
    decisions = [
        {"nom": "_valider", "texte": "Valider la liste", "style": "valider"},
        {"nom": "_refuser", "texte": "Refuser la liste", "style": "refuser"},
    ]

    def get_fieldsets(self, request, obj=None):
        """Champs affiches : moins nombreux a la creation."""
        champs = ["election", "directeur", "nom_liste", "slogan", "logo"]
        if obj is None:
            return [(None, {"fields": champs})]
        validation = ["statut", "lien_programme"]
        if self.has_change_permission(request, obj):
            validation.append("motif")
        return [("Fiche", {"fields": champs}), ("Validation", {"fields": validation})]

    def get_inlines(self, request, obj):
        """Les membres et l'historique apparaissent apres la creation."""
        return [MembreInline, SuiviInline] if obj else []

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Propose seulement les elections encore modifiables."""
        if db_field.name == "election":
            kwargs["queryset"] = Election.objects.filter(statut__in=ELECTIONS_MODIFIABLES)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @admin.display(description="Programme")
    def programme(self, obj):
        programme = getattr(obj, "programme", None)
        return programme.get_statut_validation_display() if programme else "Pas encore redige"

    @admin.display(description="Programme")
    def lien_programme(self, obj):
        """Lien vers le programme de la liste."""
        programme = Programme.objects.filter(candidature=obj).first()
        if programme is None:
            return "Pas encore redige"
        adresse = reverse("admin:campagnes_programme_change", args=[programme.pk])
        statut = programme.get_statut_validation_display()
        return format_html('<a href="{}">Lire et valider le programme</a> ({})', adresse, statut)

    def save_model(self, request, obj, form, change):
        """Enregistre la fiche et la decision de l'administrateur."""
        if "_valider" in request.POST:
            obj.statut = Candidature.Statut.VALIDEE
        elif "_refuser" in request.POST:
            obj.statut = Candidature.Statut.REFUSEE
        super().save_model(request, obj, form, change)

        if "_valider" in request.POST:
            noter(obj, SuiviDossier.Etape.VALIDATION, "La liste a ete validee.")
        elif "_refuser" in request.POST:
            noter(obj, SuiviDossier.Etape.REFUS, form.cleaned_data["motif"])

    @admin.action(description="Valider les listes soumises", permissions=["change"])
    def valider(self, request, queryset):
        """Valide plusieurs listes en une fois."""
        listes = queryset.filter(
            statut=Candidature.Statut.SOUMISE, election__statut__in=ELECTIONS_MODIFIABLES
        )
        nombre = 0
        for candidature in listes:
            candidature.statut = Candidature.Statut.VALIDEE
            candidature.save(update_fields=["statut"])
            noter(candidature, SuiviDossier.Etape.VALIDATION, "La liste a ete validee.")
            nombre += 1
        self.message_user(request, f"{nombre} liste(s) validee(s).", messages.SUCCESS)


class ProgrammeAdminForm(ProgrammeForm):
    """Programme dans l'admin, avec les corrections a demander."""

    class Meta(ProgrammeForm.Meta):
        fields = ["candidature", "resume", "axes", "document_pdf", "commentaire_admin"]
        labels = {**ProgrammeForm.Meta.labels, "commentaire_admin": "Corrections a demander"}

    def clean(self):
        """Verifie ce qu'il faut pour valider ou demander une correction."""
        super().clean()
        donnees = self.cleaned_data
        if "_corriger" in self.data and not donnees.get("commentaire_admin"):
            self.add_error("commentaire_admin", "Indiquez au directeur ce qu'il doit corriger.")
        if "_valider" in self.data and not (donnees.get("resume") and donnees.get("axes")):
            raise forms.ValidationError("Le resume et les axes sont necessaires pour valider.")
        return donnees


@admin.register(Programme)
class ProgrammeAdmin(FigeApresOuverture, admin.ModelAdmin):
    """Page « Programmes » de l'admin."""

    form = ProgrammeAdminForm
    list_display = ("candidature", "statut_validation")
    list_filter = ("statut_validation", "candidature__election")
    list_select_related = ("candidature__election",)
    search_fields = ("candidature__nom_liste",)
    fieldsets = [
        ("Programme", {"fields": ["candidature", "resume", "axes", "document_pdf"]}),
        ("Validation", {"fields": ["statut_validation", "commentaire_admin"]}),
    ]
    decisions = [
        {"nom": "_valider", "texte": "Valider le programme", "style": "valider"},
        {"nom": "_corriger", "texte": "Demander une correction", "style": "refuser"},
    ]

    def election_de(self, obj):
        """Election a laquelle appartient le programme."""
        return obj.candidature.election

    def get_readonly_fields(self, request, obj=None):
        """La liste ne change plus apres la creation du programme."""
        return ("statut_validation", "candidature") if obj else ("statut_validation",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Propose seulement les listes sans programme."""
        if db_field.name == "candidature":
            kwargs["queryset"] = Candidature.objects.filter(
                election__statut__in=ELECTIONS_MODIFIABLES, programme=None
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        """Enregistre le programme et la decision de l'administrateur."""
        if "_valider" in request.POST:
            obj.statut_validation = Programme.Validation.VALIDE
            obj.commentaire_admin = ""
        elif "_corriger" in request.POST:
            obj.statut_validation = Programme.Validation.A_CORRIGER
        super().save_model(request, obj, form, change)

        if "_valider" in request.POST:
            noter(obj.candidature, SuiviDossier.Etape.VALIDATION, "Le programme a ete valide.")
        elif "_corriger" in request.POST:
            noter(obj.candidature, SuiviDossier.Etape.CORRECTION, obj.commentaire_admin)
