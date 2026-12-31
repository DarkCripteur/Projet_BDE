"""Elections et liste electorale dans l'admin."""

from django import forms
from django.contrib import admin
from django.db.models import Count, Q

from config.admin import SansSuppressionGroupee

from .forms import ElectionForm
from .models import Election, InscriptionElectorale
from .services import participation

# Ce que l'administrateur peut faire a chaque etape, avec le texte de confirmation.
ACTIONS = {
    Election.Statut.PREPARATION: {
        "statut": Election.Statut.CAMPAGNE,
        "texte": "Lancer la campagne",
        "aide": "L'election et ses listes validees deviennent visibles pour les etudiants.",
    },
    Election.Statut.CAMPAGNE: {
        "statut": Election.Statut.VOTE_OUVERT,
        "texte": "Ouvrir le vote",
        "aide": "Le calendrier, les listes et les programmes ne pourront plus etre modifies.",
    },
    Election.Statut.VOTE_OUVERT: {
        "statut": Election.Statut.CLOTURE,
        "texte": "Cloturer le vote",
        "aide": "Plus aucun etudiant ne pourra voter. Cette action est definitive.",
    },
}


@admin.register(Election)
class ElectionAdmin(SansSuppressionGroupee, admin.ModelAdmin):
    """Page « Elections » de l'admin."""

    form = ElectionForm
    change_form_template = "admin/elections/pilotage.html"
    list_display = ("titre", "annee_universitaire", "statut", "debut_vote", "fin_vote", "votants")
    list_filter = ("statut",)
    search_fields = ("titre", "annee_universitaire")
    ordering = ("-debut_vote",)
    fieldsets = [
        ("Election", {"fields": ["titre", "annee_universitaire"]}),
        ("Campagne", {"fields": ["debut_campagne", "fin_campagne"]}),
        ("Vote", {"fields": ["debut_vote", "fin_vote"]}),
    ]

    def get_queryset(self, request):
        """Compte les inscrits et les votants de chaque election."""
        return (
            super()
            .get_queryset(request)
            .annotate(
                nb_inscrits=Count("inscriptions"),
                nb_votants=Count("inscriptions", filter=Q(inscriptions__a_vote=True)),
            )
        )

    @admin.display(description="Votants / inscrits")
    def votants(self, obj):
        return f"{obj.nb_votants} / {obj.nb_inscrits}"

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Une seule case pour la date et l'heure."""
        champ = super().formfield_for_dbfield(db_field, request, **kwargs)
        if isinstance(champ, forms.SplitDateTimeField):
            return db_field.formfield(widget=self.form.Meta.widgets[db_field.name])
        return champ

    def has_change_permission(self, request, obj=None):
        """Calendrier modifiable avant l'ouverture du vote."""
        autorise = super().has_change_permission(request, obj)
        return autorise and (obj is None or obj.est_modifiable)

    def has_delete_permission(self, request, obj=None):
        """Suppression possible avant l'ouverture du vote."""
        autorise = super().has_delete_permission(request, obj)
        return autorise and (obj is None or obj.est_modifiable)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        """Ajoute les etapes et les boutons de l'election a la page."""
        if obj:
            codes = Election.Statut.values
            position = codes.index(obj.statut)
            etats = ["passee"] * position + ["actuelle"] + ["a_venir"] * len(codes)
            context.update(
                etapes=[
                    {"nom": nom, "etat": etat} for nom, etat in zip(Election.Statut.labels, etats)
                ],
                action=ACTIONS.get(obj.statut),
                participation=participation(obj),
                nb_listes=obj.candidatures.filter(statut="validee").count(),
            )
        return super().render_change_form(request, context, add, change, form_url, obj)


@admin.register(InscriptionElectorale)
class InscriptionElectoraleAdmin(SansSuppressionGroupee, admin.ModelAdmin):
    """Page « Liste electorale » de l'admin."""

    list_display = ("matricule", "nom", "filiere", "election", "a_vote")
    list_display_links = ("matricule", "nom")
    list_filter = ("election", "a_vote")
    list_select_related = ("electeur", "election")
    search_fields = ("electeur__matricule", "electeur__last_name", "electeur__first_name")
    ordering = ("electeur__matricule",)
    autocomplete_fields = ("electeur",)

    @admin.display(description="Matricule", ordering="electeur__matricule")
    def matricule(self, obj):
        return obj.electeur.matricule or obj.electeur.username

    @admin.display(description="Nom", ordering="electeur__last_name")
    def nom(self, obj):
        return obj.electeur.nom_affiche

    @admin.display(description="Filiere", ordering="electeur__filiere")
    def filiere(self, obj):
        return obj.electeur.filiere

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Propose seulement les elections non cloturees."""
        if db_field.name == "election":
            kwargs["queryset"] = Election.objects.exclude(
                statut__in=[Election.Statut.CLOTURE, Election.Statut.PUBLIE]
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def has_change_permission(self, request, obj=None):
        """Une inscription ne se modifie pas."""
        # « A vote » ne se modifie jamais a la main : une inscription s'ajoute ou se retire.
        return obj is None and super().has_change_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        """« A vote » s'affiche sans se modifier."""
        return ("a_vote",)

    def has_delete_permission(self, request, obj=None):
        """On ne retire pas un etudiant qui a vote."""
        autorise = super().has_delete_permission(request, obj)
        return autorise and (obj is None or not (obj.a_vote or obj.election.est_depouillable))
