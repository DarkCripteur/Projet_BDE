from django.test import TestCase
from django.urls import reverse

from campagnes.models import Candidature
from comptes.models import Utilisateur
from comptes.tests import creer_compte
from elections.models import Election
from elections.tests import creer_election

from .models import Bulletin
from .services import VoteRefuse, voter

Statut = Election.Statut


class VoteTests(TestCase):
    def setUp(self):
        self.election = creer_election(Statut.VOTE_OUVERT)
        self.liste = self.creer_liste("Horizon", "validee")
        self.etudiant = creer_compte("E1")
        self.inscription = self.election.inscriptions.create(electeur=self.etudiant)
        self.client.force_login(self.etudiant)

    def creer_liste(self, nom, statut, election=None):
        return Candidature.objects.create(
            election=election or self.election,
            directeur=creer_compte(f"D-{nom}", Utilisateur.Role.DIRECTEUR),
            nom_liste=nom,
            statut=statut,
        )

    def poster(self, choix):
        donnees = {"choix": choix, "confirme": "oui"}
        return self.client.post(reverse("vote:voter"), donnees, follow=True)

    def test_vote_pour_une_liste(self):
        self.assertContains(self.client.get(reverse("vote:voter")), "Horizon")
        reponse = self.poster(self.liste.pk)
        self.inscription.refresh_from_db()
        self.assertTrue(self.inscription.a_vote)
        self.assertEqual(Bulletin.objects.get().candidature, self.liste)
        self.assertContains(reponse, self.inscription.reference)
        self.assertNotContains(reponse, "Horizon")

    def test_rien_n_est_enregistre_avant_la_confirmation(self):
        reponse = self.client.post(reverse("vote:voter"), {"choix": self.liste.pk})
        self.assertContains(reponse, "Confirmer votre vote")
        self.assertContains(reponse, "Horizon")
        self.inscription.refresh_from_db()
        self.assertFalse(self.inscription.a_vote or Bulletin.objects.exists())

    def test_vote_blanc(self):
        self.poster("blanc")
        self.assertTrue(Bulletin.objects.get().vote_blanc)

    def test_un_seul_vote(self):
        self.poster(self.liste.pk)
        self.poster("blanc")
        with self.assertRaises(VoteRefuse):
            voter(self.etudiant, self.election.pk)
        self.assertEqual(Bulletin.objects.count(), 1)

    def test_le_bulletin_ne_designe_personne(self):
        """Ni electeur, ni date, ni numero d'ordre."""
        champs = {champ.name for champ in Bulletin._meta.get_fields()}
        self.assertEqual(champs, {"id", "election", "candidature", "vote_blanc"})
        self.assertEqual(Bulletin._meta.pk.get_internal_type(), "UUIDField")

    def test_reserve_aux_inscrits(self):
        intrus = creer_compte("E2")
        self.client.force_login(intrus)
        self.assertContains(self.poster("blanc"), "pas inscrit")
        with self.assertRaises(VoteRefuse):
            voter(intrus, self.election.pk)
        self.assertFalse(Bulletin.objects.exists())

    def test_seulement_pendant_le_vote(self):
        for statut, debut, fin in (
            (Statut.CAMPAGNE, -1, 1),
            (Statut.CLOTURE, -1, 1),
            (Statut.VOTE_OUVERT, -5, -1),
            (Statut.VOTE_OUVERT, 1, 5),
        ):
            election = creer_election(statut, debut, fin)
            election.inscriptions.create(electeur=self.etudiant)
            with self.assertRaises(VoteRefuse):
                voter(self.etudiant, election.pk)
        self.assertFalse(Bulletin.objects.exists())

    def test_choix_impossibles(self):
        refusee = self.creer_liste("Refusee", "refusee")
        ailleurs = self.creer_liste("Ailleurs", "validee", creer_election())
        for choix in (refusee.pk, ailleurs.pk, "", "x"):
            self.poster(choix)
        for liste in (refusee, ailleurs):
            with self.assertRaises(VoteRefuse):
                voter(self.etudiant, self.election.pk, liste.pk)
        self.inscription.refresh_from_db()
        self.assertFalse(self.inscription.a_vote or Bulletin.objects.exists())

    def test_confirmation_apres_le_vote_seulement(self):
        self.assertEqual(self.client.get(reverse("vote:confirmation")).status_code, 404)

    def test_les_bulletins_ne_sont_pas_dans_l_admin(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.assertEqual(self.client.get("/admin/vote/bulletin/").status_code, 404)
