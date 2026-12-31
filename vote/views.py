from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone

from campagnes.models import Candidature
from elections.models import InscriptionElectorale

from .models import Bulletin


@login_required
def voter(request):
    if request.user.role != "etudiant":
        raise PermissionDenied

    inscriptions = InscriptionElectorale.objects.filter(electeur=request.user)
    if not inscriptions.exists(): 
        messages.error(request, "Vous n'êtes pas inscrit sur la liste électorale.")
        return redirect("accueil")

    maintenant = timezone.now()
    inscription = (
        inscriptions.select_related("election")
        .filter(
            election__statut="vote_ouvert",
            election__debut_vote__lte=maintenant,
            election__fin_vote__gte=maintenant,
        )
        .first()
    )
    if inscription is None:  # R3
        messages.error(request, "Le vote n'est pas ouvert actuellement.")
        return redirect("accueil")

    if inscription.a_vote:  # R2
        messages.error(request, "Vous avez déjà voté.")
        return redirect("accueil")

    election = inscription.election
    listes = Candidature.objects.filter(
        election=election, statut=Candidature.Statut.VALIDEE
    )

    if request.method == "POST":
        choix = request.POST.get("choix")
        if choix == "blanc":
            candidature = None
        else:
            candidature = listes.filter(pk=choix).first() if choix else None
            if candidature is None:
                messages.error(request, "Choix invalide.")
                return redirect("vote:voter")

        with transaction.atomic():
            
            inscription = InscriptionElectorale.objects.select_for_update().get(
                pk=inscription.pk
            )
            if inscription.a_vote:
                messages.error(request, "Vous avez déjà voté.")
                return redirect("accueil")
            Bulletin.objects.create(election=election, candidature=candidature)
            inscription.a_vote = True
            inscription.save()
        return redirect("vote:confirmation")

    return render(request, "vote/voter.html", {"election": election, "listes": listes})


@login_required
def confirmation(request):
    return render(request, "vote/confirmation.html")