from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from elections.models import Election

from .models import Candidature, Programme

Utilisateur = get_user_model()

FORMSET = {
    "membres-TOTAL_FORMS": "0",
    "membres-INITIAL_FORMS": "0",
    "membres-MIN_NUM_FORMS": "0",
    "membres-MAX_NUM_FORMS": "1000",
}


class CampagnesTests(TestCase):
    def setUp(self):
        maintenant = timezone.now()
        self.election = Election.objects.create(
            titre="BDE",
            annee_universitaire="2026-2027",
            debut_campagne=maintenant - timedelta(days=5),
            fin_campagne=maintenant + timedelta(days=5),
            debut_vote=maintenant + timedelta(days=6),
            fin_vote=maintenant + timedelta(days=7),
            statut="campagne",
        )
        self.directeur = Utilisateur.objects.create_user(
            username="d1", password="x", role="directeur", matricule="D1"
        )
        self.etudiant = Utilisateur.objects.create_user(
            username="e1", password="x", role="etudiant", matricule="E1"
        )
        self.admin = Utilisateur.objects.create_user(
            username="a1", password="x", role="admin", matricule="A1"
        )
        self.candidature = Candidature.objects.create(
            election=self.election,
            nom_liste="Liste A",
            directeur=self.directeur,
            statut=Candidature.Statut.VALIDEE,
        )

    def test_programme_non_valide_invisible(self):  # R4
        Programme.objects.create(
            candidature=self.candidature,
            statut_validation=Programme.Validation.SOUMIS,
        )
        self.client.force_login(self.etudiant)
        r = self.client.get(reverse("campagnes:programme", args=[self.candidature.pk]))
        self.assertEqual(r.status_code, 404)

    def test_programme_valide_visible(self):  # R4
        Programme.objects.create(
            candidature=self.candidature,
            statut_validation=Programme.Validation.VALIDE,
        )
        self.client.force_login(self.etudiant)
        r = self.client.get(reverse("campagnes:programme", args=[self.candidature.pk]))
        self.assertEqual(r.status_code, 200)

    def test_modification_bloquee_vote_ouvert(self):  # R4
        self.election.statut = "vote_ouvert"
        self.election.save()
        self.client.force_login(self.directeur)
        data = {"nom_liste": "Autre nom", "slogan": "", **FORMSET}
        r = self.client.post(reverse("campagnes:ma_liste"), data)
        self.assertEqual(r.status_code, 403)
        self.candidature.refresh_from_db()
        self.assertEqual(self.candidature.nom_liste, "Liste A")

    def test_programme_bloque_vote_ouvert(self):  # R4
        self.election.statut = "vote_ouvert"
        self.election.save()
        self.client.force_login(self.directeur)
        r = self.client.post(reverse("campagnes:mon_programme"), {"resume": "x"})
        self.assertEqual(r.status_code, 403)

    def test_modification_repasse_en_brouillon(self):
        Programme.objects.create(
            candidature=self.candidature,
            statut_validation=Programme.Validation.VALIDE,
        )
        self.client.force_login(self.directeur)
        self.client.post(reverse("campagnes:mon_programme"), {"resume": "nouveau"})
        programme = Programme.objects.get(candidature=self.candidature)
        self.assertEqual(programme.statut_validation, Programme.Validation.BROUILLON)

    def test_roles_cote_serveur(self):
        self.client.force_login(self.etudiant)
        self.assertEqual(self.client.get(reverse("campagnes:validation")).status_code, 403)
        self.assertEqual(self.client.get(reverse("campagnes:ma_liste")).status_code, 403)
        self.client.force_login(self.directeur)
        self.assertEqual(self.client.get(reverse("campagnes:validation")).status_code, 403)

    def test_admin_valide_une_liste(self):
        self.candidature.statut = Candidature.Statut.SOUMISE
        self.candidature.save()
        self.client.force_login(self.admin)
        self.client.post(
            reverse("campagnes:validation"),
            {"type": "candidature", "pk": self.candidature.pk, "action": "valider"},
        )
        self.candidature.refresh_from_db()
        self.assertEqual(self.candidature.statut, Candidature.Statut.VALIDEE)