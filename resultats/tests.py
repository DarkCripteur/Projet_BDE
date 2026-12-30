from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from campagnes.models import Candidature
from comptes.models import Utilisateur
from comptes.tests import creer_compte
from elections.models import Election
from elections.tests import creer_election
from vote.models import Bulletin

from .models import PublicationResultat
from .services import calculer_resultats

Statut = Election.Statut


class ResultatsTests(TestCase):
    def setUp(self):
        self.admin = creer_compte("A1", Utilisateur.Role.ADMIN)
        self.election = creer_election(Statut.CLOTURE)
        # Trois voix pour Horizon, une pour Vision, un vote blanc, un abstentionniste.
        self.horizon = self.creer_liste("Horizon")
        self.vision = self.creer_liste("Vision <b> & Co")
        self.voter(self.horizon, self.horizon, self.horizon, self.vision, None)
        self.election.inscriptions.create(electeur=creer_compte("ABSENT"))

    def creer_liste(self, nom, statut=Candidature.Statut.VALIDEE):
        return Candidature.objects.create(
            election=self.election,
            directeur=creer_compte(f"DIR-{nom[:8]}", Utilisateur.Role.DIRECTEUR),
            nom_liste=nom,
            slogan="Slogan",
            statut=statut,
        )

    def voter(self, *choix):
        for candidature in choix:
            numero = self.election.inscriptions.count()
            self.election.inscriptions.create(electeur=creer_compte(f"E{numero}"), a_vote=True)
            Bulletin.objects.create(
                election=self.election, candidature=candidature, vote_blanc=candidature is None
            )

    def adresse(self, nom):
        return reverse(f"resultats:{nom}", args=[self.election.pk])

    def publier(self):
        self.client.force_login(self.admin)
        return self.client.post(self.adresse("publier"))

    def test_chiffres(self):
        resultats = calculer_resultats(self.election)
        self.assertEqual([liste["voix"] for liste in resultats["listes"]], [3, 1])
        self.assertEqual(resultats["listes"][0]["pourcentage"], 60)
        self.assertEqual(resultats["total_blancs"], 1)
        self.assertEqual(resultats["total_exprimes"], 4)
        self.assertEqual(resultats["participation"], 83.33)
        self.assertEqual(resultats["liste_elue"]["nom"], "Horizon")
        self.assertTrue(resultats["est_coherent"])

    def test_egalite(self):
        self.voter(self.vision, self.vision)
        resultats = calculer_resultats(self.election)
        self.assertIsNone(resultats["liste_elue"])
        self.assertEqual(len(resultats["egalite"]), 2)
        self.publier()
        self.assertContains(self.client.get(self.adresse("publics")), "Egalite")

    def test_aucun_bulletin(self):
        self.election = creer_election(Statut.CLOTURE)
        self.assertIsNone(calculer_resultats(self.election)["liste_elue"])
        self.publier()
        self.assertContains(self.client.get(self.adresse("publics")), "Aucune voix exprimee")

    def test_une_liste_refusee_avec_des_voix_reste_visible(self):
        refusee = self.creer_liste("Refusee", Candidature.Statut.REFUSEE)
        self.creer_liste("Brouillon", Candidature.Statut.BROUILLON)
        self.voter(refusee)
        noms = [liste["nom"] for liste in calculer_resultats(self.election)["listes"]]
        self.assertIn("Refusee", noms)
        self.assertNotIn("Brouillon", noms)

    def test_ecart_signale_a_l_administrateur(self):
        Bulletin.objects.create(election=self.election, vote_blanc=True)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.adresse("administration")), "Verifiez cet ecart")

    def test_aucun_chiffre_avant_la_cloture(self):
        for statut in (Statut.PREPARATION, Statut.CAMPAGNE, Statut.VOTE_OUVERT):
            self.election.statut = statut
            self.election.save()
            with self.assertRaises(ValueError):
                calculer_resultats(self.election)
            self.client.force_login(self.admin)
            reponse = self.client.get(self.adresse("administration"))
            self.assertContains(reponse, "n'est pas cloture")
            self.assertNotContains(reponse, "Horizon")
            self.assertEqual(self.client.get(self.adresse("exporter")).status_code, 404)

    def test_resultats_non_publies(self):
        reponse = self.client.get(self.adresse("publics"))
        self.assertContains(reponse, "Resultats disponibles apres la cloture")
        self.assertNotContains(reponse, "Horizon")

    def test_publication(self):
        self.assertRedirects(self.publier(), self.adresse("administration"))
        self.election.refresh_from_db()
        self.assertEqual(self.election.statut, Statut.PUBLIE)
        self.client.logout()
        self.assertContains(self.client.get(self.adresse("publics")), "Liste elue")
        self.assertContains(self.client.get(reverse("resultats:liste")), self.election.titre)

    def test_publication_refusee_avant_la_cloture(self):
        self.election.statut = Statut.VOTE_OUVERT
        self.election.save()
        self.publier()
        self.assertFalse(PublicationResultat.objects.exists())

    def test_administration_reservee_aux_admins(self):
        for nom in ("administration", "exporter", "publier"):
            envoyer = self.client.post if nom == "publier" else self.client.get
            self.client.logout()
            self.assertEqual(envoyer(self.adresse(nom)).status_code, 302)
            self.client.force_login(Utilisateur.objects.get(matricule="ABSENT"))
            self.assertEqual(envoyer(self.adresse(nom)).status_code, 403)

    def test_export_excel_memes_chiffres(self):
        self.client.force_login(self.admin)
        reponse = self.client.get(self.adresse("exporter"), {"format": "xlsx"})
        feuille = load_workbook(BytesIO(reponse.content)).active
        valeurs = {ligne[0]: ligne[1] for ligne in feuille.iter_rows(min_row=5, values_only=True)}
        self.assertEqual(valeurs["Horizon"], 3)
        self.assertEqual(valeurs["Votes blancs"], 1)
        self.assertEqual(valeurs["Bulletins"], 5)

    def test_export_pdf_avec_caracteres_speciaux(self):
        self.election.titre = "BDE <b> & associes"
        self.election.save()
        self.client.force_login(self.admin)
        reponse = self.client.get(self.adresse("exporter"), {"format": "pdf"})
        self.assertTrue(reponse.content.startswith(b"%PDF"))

    def test_format_inconnu(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(self.adresse("exporter"), {"format": "doc"}).status_code, 404
        )


class ParcoursCompletTests(TestCase):
    """De la creation de l'election a la publication, par les pages du site."""

    def test_de_bout_en_bout(self):
        admin = creer_compte("A1", Utilisateur.Role.ADMIN)
        etudiant = creer_compte("E1")
        self.client.force_login(admin)
        election = creer_election()

        self.client.post(reverse("elections:inscrire_etudiants", args=[election.pk]))
        for etape in (Statut.CAMPAGNE, Statut.VOTE_OUVERT):
            self.client.post(reverse("elections:changer_etape", args=[election.pk, etape]))

        self.client.force_login(etudiant)
        self.client.post(reverse("vote:voter"), {"choix": "blanc"})
        self.client.force_login(admin)
        self.client.post(reverse("elections:changer_etape", args=[election.pk, Statut.CLOTURE]))
        self.client.post(reverse("resultats:publier", args=[election.pk]))

        self.client.force_login(etudiant)
        self.assertEqual(
            self.client.get(reverse("resultats:publics", args=[election.pk])).status_code, 200
        )


class PagesPubliquesTests(TestCase):
    def test_pages_ouvertes_a_tous(self):
        for nom in ("accueil", "a_propos", "missions", "resultats:liste", "comptes:oubli"):
            self.assertEqual(self.client.get(reverse(nom)).status_code, 200, nom)

    def test_erreur_404(self):
        self.assertContains(self.client.get("/rien/"), "Page introuvable", status_code=404)
