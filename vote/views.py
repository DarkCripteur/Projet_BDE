"""Pages du vote."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from campagnes.models import Candidature
from elections.services import election_du_moment

from . import services
from .forms import BulletinForm


@login_required
def voter(request):
    """Bulletin de vote : choisir, relire, puis confirmer."""
    election = election_du_moment()
    inscription = election and election.inscriptions.filter(electeur=request.user).first()
    if inscription and inscription.a_vote:
        return redirect("vote:confirmation")

    if not (inscription and election.vote_possible and request.user.est_etudiant):
        return render(
            request, "vote/ferme.html", {"election": election, "inscription": inscription}
        )

    candidatures = election.candidatures.filter(statut=Candidature.Statut.VALIDEE).order_by(
        "nom_liste"
    )
    form = BulletinForm(request.POST or None, candidatures=candidatures)
    if request.method == "POST" and form.is_valid():
        # Premier envoi : l'etudiant relit son choix. Rien n'est encore enregistre.
        if "confirme" not in request.POST:
            return render(
                request, "vote/verification.html", {"form": form, "choix": form.nom_du_choix}
            )
        try:
            services.voter(request.user, election.pk, form.candidature_id)
        except services.VoteRefuse as erreur:
            messages.error(request, str(erreur))
            return redirect("elections:accueil")
        return redirect("vote:confirmation")

    return render(
        request,
        "vote/bulletin.html",
        {"election": election, "candidatures": candidatures, "form": form},
    )


@login_required
def confirmation(request):
    """Prouve la participation, sans jamais rappeler le choix."""
    inscription = get_object_or_404(
        request.user.inscriptions.select_related("election"),
        election=election_du_moment(),
        a_vote=True,
    )
    return render(request, "vote/confirmation.html", {"inscription": inscription})
