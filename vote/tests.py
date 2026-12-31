from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from campagnes.models import Candidature
from elections.models import Election, InscriptionElectorale

from .models import Bulletin

Utilisateur = get_user_model()


class VoteTests(TestCase):
    def setUp(self):
        maintenant = timezone.now()
        self.election = Election.objects.create(
            titre="BDE",
            annee_universitaire="2026-2027",
            debut_campagne=maintenant - timedelta(days=5),
            fin_campagne=maintenant - timedelta(days=1),
            debut_vote=maintenant - timedelta(hours=1),
            fin_vote=maintenant + timedelta(hours=1),
            statut="vote_ouvert",
        )
        directeur = Utilisateur.objects.create_user(
            username="d1", password="x", role="directeur", matricule="D1"
        )
        self.liste = Candidature.objects.create(
            election=self.election,
            nom_liste="Liste A",
            directeur=directeur,
            statut=Candidature.Statut.VALIDEE,
        )
        self.etudiant = Utilisateur.objects.create_user(
            username="e1", password="x", role="etudiant", matricule="E1"
        )
        self.inscription = InscriptionElectorale.objects.create(
            election=self.election, electeur=self.etudiant
        )
        self.url = reverse("vote:voter")

    def test_vote_valide(self):
        self.client.force_login(self.etudiant)
        r = self.client.post(self.url, {"choix": self.liste.pk})
        self.assertRedirects(r, reverse("vote:confirmation"))
        self.assertEqual(Bulletin.objects.count(), 1)
        self.inscription.refresh_from_db()
        self.assertTrue(self.inscription.a_vote)

    def test_vote_blanc(self):
        self.client.force_login(self.etudiant)
        self.client.post(self.url, {"choix": "blanc"})
        self.assertEqual(Bulletin.objects.filter(candidature__isnull=True).count(), 1)

    def test_non_inscrit_refuse(self):  # R1
        autre = Utilisateur.objects.create_user(
            username="e2", password="x", role="etudiant", matricule="E2"
        )
        self.client.force_login(autre)
        self.client.post(self.url, {"choix": self.liste.pk})
        self.assertEqual(Bulletin.objects.count(), 0)

    def test_double_vote_refuse(self):  # R2
        self.client.force_login(self.etudiant)
        self.client.post(self.url, {"choix": self.liste.pk})
        self.client.post(self.url, {"choix": self.liste.pk})
        self.assertEqual(Bulletin.objects.count(), 1)

    def test_hors_plage_refuse(self):  # R3
        self.election.fin_vote = timezone.now() - timedelta(minutes=1)
        self.election.save()
        self.client.force_login(self.etudiant)
        self.client.post(self.url, {"choix": self.liste.pk})
        self.assertEqual(Bulletin.objects.count(), 0)

    def test_vote_ferme_refuse(self):  # R3
        self.election.statut = "cloture"
        self.election.save()
        self.client.force_login(self.etudiant)
        self.client.post(self.url, {"choix": self.liste.pk})
        self.assertEqual(Bulletin.objects.count(), 0)

    def test_bulletin_anonyme(self):  # R5
        modeles_lies = {
            f.related_model
            for f in Bulletin._meta.get_fields()
            if f.is_relation and f.related_model
        }
        self.assertNotIn(Utilisateur, modeles_lies)
        self.assertNotIn(InscriptionElectorale, modeles_lies)

    def test_choix_non_reaffiche(self):  # R5
        self.client.force_login(self.etudiant)
        r = self.client.post(self.url, {"choix": self.liste.pk}, follow=True)
        self.assertNotContains(r, "Liste A")