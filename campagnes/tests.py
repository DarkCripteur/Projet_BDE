import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from comptes.models import Utilisateur
from comptes.tests import creer_compte
from elections.models import Election
from elections.tests import creer_election

from .models import Candidature, Programme

PDF = b"%PDF-1.4 programme"


def image_png():
    sortie = BytesIO()
    Image.new("RGB", (20, 20), "royalblue").save(sortie, "PNG")
    return sortie.getvalue()


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class DossierTests(TestCase):
    def setUp(self):
        self.admin = creer_compte("A1", Utilisateur.Role.ADMIN)
        self.directeur = creer_compte("D1", Utilisateur.Role.DIRECTEUR)
        self.etudiant = creer_compte("E1")
        self.election = creer_election(Election.Statut.CAMPAGNE)
        self.liste = Candidature.objects.create(
            election=self.election, directeur=self.directeur, nom_liste="Horizon"
        )
        self.client.force_login(self.directeur)

    def poster(self, nom, donnees=None, *args):
        return self.client.post(reverse(f"campagnes:{nom}", args=args), donnees or {}, follow=True)

    def remplir(self):
        self.poster("ma_liste", {"nom_liste": "Horizon", "slogan": "Plus unis"})
        self.poster(
            "membres", {"nom_complet": "Awa Diop", "matricule": "M1", "fonction": "Presidente"}
        )
        self.poster("mon_programme", {"resume": "Notre vision", "axes": "Un club\nUn forum"})
        self.liste.refresh_from_db()

    def decider(self, objet, bouton, **champs):
        """L'administrateur ouvre la fiche dans l'admin et clique sur un bouton."""
        self.client.force_login(self.admin)
        modele = objet._meta.model_name
        if modele == "candidature":
            donnees = {
                "election": objet.election_id,
                "directeur": objet.directeur_id,
                "nom_liste": objet.nom_liste,
                "slogan": objet.slogan,
            }
            for prefixe in ("membres", "suivi"):
                donnees |= {f"{prefixe}-TOTAL_FORMS": 0, f"{prefixe}-INITIAL_FORMS": 0}
        else:
            donnees = {"resume": objet.resume, "axes": objet.axes, "commentaire_admin": ""}
        reponse = self.client.post(
            reverse(f"admin:campagnes_{modele}_change", args=[objet.pk]),
            donnees | champs | {bouton: "oui"},
        )
        objet.refresh_from_db()
        self.client.force_login(self.directeur)
        return reponse

    def test_parcours_complet(self):
        self.assertContains(self.poster("soumission"), "Il reste a completer")
        self.remplir()
        self.poster("soumission")
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.statut, "soumise")
        self.assertEqual(self.liste.programme.statut_validation, "soumis")

        # L'administrateur demande une correction, puis valide.
        programme = self.liste.programme
        self.assertEqual(self.decider(programme, "_corriger").status_code, 200)
        self.assertEqual(programme.statut_validation, "soumis")
        self.decider(programme, "_corriger", commentaire_admin="Precisez le forum")
        self.assertEqual(programme.statut_validation, "a_corriger")
        page = self.client.get(reverse("campagnes:tableau_bord"))
        self.assertContains(page, "Precisez le forum")
        self.assertContains(page, "Une correction est demandee")

        self.poster("mon_programme", {"resume": "Notre vision", "axes": "Un forum en mai"})
        self.poster("soumission")
        self.decider(self.liste, "_valider")
        programme.refresh_from_db()
        self.decider(programme, "_valider")
        self.assertEqual((self.liste.statut, programme.statut_validation), ("validee", "valide"))
        self.assertContains(self.client.get(reverse("campagnes:soumission")), "sont valides")

    def test_modifier_une_liste_validee_demande_une_nouvelle_validation(self):
        self.remplir()
        Candidature.objects.update(statut="validee")
        self.poster("ma_liste", {"nom_liste": "Horizon", "slogan": "Plus unis"})
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.statut, "validee")
        self.poster("ma_liste", {"nom_liste": "Autre nom", "slogan": "Plus unis"})
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.statut, "brouillon")

    def test_nom_deja_pris(self):
        autre = creer_compte("D2", Utilisateur.Role.DIRECTEUR)
        Candidature.objects.create(election=self.election, directeur=autre, nom_liste="Avenir")
        reponse = self.poster("ma_liste", {"nom_liste": "avenir", "slogan": "S"})
        self.assertContains(reponse, "porte deja ce nom")

    def test_liste_dans_deux_elections(self):
        ancienne = creer_election(Election.Statut.PUBLIE)
        Candidature.objects.create(
            election=ancienne, directeur=self.directeur, nom_liste="Ancienne"
        )
        self.assertContains(self.client.get(reverse("campagnes:ma_liste")), "Horizon")

    def test_directeur_sans_liste(self):
        self.client.force_login(creer_compte("D2", Utilisateur.Role.DIRECTEUR))
        for nom in ("tableau_bord", "ma_liste", "membres", "mon_programme", "soumission"):
            reponse = self.client.get(reverse(f"campagnes:{nom}"))
            self.assertContains(reponse, "Aucune liste ne vous est attribuee")

    def test_membre_d_une_autre_liste_inaccessible(self):
        autre = creer_compte("D2", Utilisateur.Role.DIRECTEUR)
        voisine = Candidature.objects.create(
            election=self.election, directeur=autre, nom_liste="Avenir"
        )
        membre = voisine.membres.create(nom_complet="Omar", matricule="M9", fonction="Tresorier")
        self.assertEqual(self.poster("membre_retirer", None, membre.pk).status_code, 404)
        self.assertTrue(voisine.membres.exists())

    def test_membres(self):
        self.remplir()
        membre = self.liste.membres.get()
        doublon = {"nom_complet": "Omar", "matricule": "m1", "fonction": "Tresorier"}
        self.assertContains(self.poster("membres", doublon), "deja dans la liste")
        self.poster("membre_modifier", doublon, membre.pk)
        membre.refresh_from_db()
        self.assertEqual(membre.fonction, "Tresorier")
        self.poster("membre_retirer", None, membre.pk)
        self.assertFalse(self.liste.membres.exists())

    def test_fichiers_controles(self):
        base = {"nom_liste": "Horizon", "slogan": "S"}
        for nom, contenu in (("a.png", b"faux"), ("a.png", image_png() + b"0" * 2**21)):
            reponse = self.poster("ma_liste", base | {"logo": SimpleUploadedFile(nom, contenu)})
            self.assertTrue(reponse.context["form"].errors["logo"])
        faux = SimpleUploadedFile("a.pdf", b"pas un pdf")
        self.assertContains(self.poster("mon_programme", {"document_pdf": faux}), "pas un PDF")

    def test_dossier_fige_apres_l_ouverture(self):
        self.remplir()
        Election.objects.update(statut=Election.Statut.VOTE_OUVERT)
        self.poster("ma_liste", {"nom_liste": "Autre", "slogan": "S"})
        self.poster("mon_programme", {"resume": "Autre", "axes": "Autre"})
        self.poster("membre_retirer", None, self.liste.membres.get().pk)
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.nom_liste, "Horizon")
        self.assertEqual(self.liste.programme.resume, "Notre vision")
        self.assertTrue(self.liste.membres.exists())
        self.assertEqual(self.decider(self.liste, "_valider").status_code, 403)
        self.assertEqual(self.decider(self.liste.programme, "_valider").status_code, 403)

    def test_visibilite(self):
        self.remplir()
        programme = self.liste.programme
        programme.document_pdf = SimpleUploadedFile("programme.pdf", PDF)
        programme.save()
        fiche = reverse("campagnes:fiche", args=[self.liste.pk])
        page = reverse("campagnes:programme", args=[self.liste.pk])

        self.client.force_login(self.etudiant)
        for adresse in (fiche, page, programme.document_pdf.url):
            self.assertEqual(self.client.get(adresse).status_code, 404, adresse)

        Candidature.objects.update(statut="validee")
        self.assertEqual(self.client.get(fiche).status_code, 200)
        self.assertEqual(self.client.get(page).status_code, 404)
        self.assertEqual(self.client.get(programme.document_pdf.url).status_code, 404)

        Programme.objects.update(statut_validation="valide")
        self.assertContains(self.client.get(page), "Un forum")
        self.assertEqual(self.client.get(programme.document_pdf.url).status_code, 200)
        for nom in ("liste", "programmes"):
            self.assertContains(self.client.get(reverse(f"campagnes:{nom}")), "Horizon")

        self.client.logout()
        self.assertEqual(self.client.get(programme.document_pdf.url).status_code, 404)

    def test_le_programme_ne_s_ouvre_pas_par_un_chemin_detourne(self):
        self.remplir()
        self.liste.programme.document_pdf.save("secret.pdf", SimpleUploadedFile("s.pdf", PDF))
        self.client.force_login(self.etudiant)
        for chemin in ("logos/../programmes/secret.pdf", "programmes//secret.pdf", "autre.txt"):
            self.assertEqual(self.client.get(f"/media/{chemin}").status_code, 404, chemin)

    def test_pages_du_directeur_reservees(self):
        self.client.force_login(self.etudiant)
        for nom in ("tableau_bord", "ma_liste", "membres", "mon_programme", "historique"):
            self.assertEqual(self.client.get(reverse(f"campagnes:{nom}")).status_code, 404)

    def test_refus_avec_motif_et_validation_groupee(self):
        self.remplir()
        self.poster("soumission")
        self.liste.refresh_from_db()
        self.assertContains(self.decider(self.liste, "_refuser"), "Expliquez le refus")
        self.decider(self.liste, "_refuser", motif="Slogan a revoir")
        self.assertEqual(self.liste.statut, "refusee")
        self.assertContains(self.client.get(reverse("campagnes:historique")), "Slogan a revoir")

        self.poster("soumission")
        self.client.force_login(self.admin)
        self.client.post(
            reverse("admin:campagnes_candidature_changelist"),
            {"action": "valider", "_selected_action": [self.liste.pk]},
        )
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.statut, "validee")

    def test_pages_de_l_admin(self):
        self.remplir()
        self.client.force_login(self.admin)
        for adresse in (
            reverse("admin:campagnes_candidature_changelist"),
            reverse("admin:campagnes_candidature_add"),
            reverse("admin:campagnes_candidature_change", args=[self.liste.pk]),
            reverse("admin:campagnes_programme_changelist"),
            reverse("admin:campagnes_programme_change", args=[self.liste.programme.pk]),
        ):
            self.assertEqual(self.client.get(adresse).status_code, 200, adresse)

    def test_creation_d_une_liste_dans_l_admin(self):
        self.client.force_login(self.admin)
        autre = creer_compte("D2", Utilisateur.Role.DIRECTEUR)
        self.client.post(
            reverse("admin:campagnes_candidature_add"),
            {"election": self.election.pk, "directeur": autre.pk, "nom_liste": "Avenir"},
        )
        self.assertEqual(autre.candidatures.get().statut, "brouillon")

    def test_page_nouvelle_liste(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("campagnes:nouvelle_liste")).status_code, 200)
        autre = creer_compte("D2", Utilisateur.Role.DIRECTEUR)
        donnees = {"election": self.election.pk, "directeur": autre.pk, "nom_liste": "horizon"}
        self.assertContains(self.poster("nouvelle_liste", donnees), "porte deja ce nom")
        self.poster("nouvelle_liste", donnees | {"nom_liste": "Avenir"})
        self.assertEqual(autre.candidatures.get().statut, "brouillon")

    def test_page_validation(self):
        self.remplir()
        self.poster("soumission")
        self.client.force_login(self.admin)
        programme = self.liste.programme
        self.assertContains(self.client.get(reverse("campagnes:validation")), "Notre vision")

        # Sans explication, ni refus ni demande de correction.
        refus = {"type": "candidature", "pk": self.liste.pk, "action": "refuser"}
        correction = {"type": "programme", "pk": programme.pk, "action": "corriger"}
        self.assertContains(self.poster("validation", refus), "Expliquez le refus")
        self.assertContains(self.poster("validation", correction), "Indiquez au directeur")

        self.poster("validation", correction | {"commentaire": "Precisez les axes"})
        self.poster("validation", refus | {"action": "valider"})
        self.liste.refresh_from_db()
        programme.refresh_from_db()
        self.assertEqual(self.liste.statut, "validee")
        self.assertEqual(programme.statut_validation, "a_corriger")
        self.assertEqual(programme.commentaire_admin, "Precisez les axes")
        self.assertEqual(self.liste.suivi.filter(etape="correction").count(), 1)
        # Une liste deja traitee ne se decide pas deux fois.
        self.assertContains(self.poster("validation", refus), "plus en attente")

    def test_validation_refuse_les_envois_invalides(self):
        self.client.force_login(self.admin)
        for donnees in ({}, {"type": "candidature", "pk": "abc", "action": "valider"}):
            self.assertEqual(self.poster("validation", donnees).status_code, 404)

    def test_validation_impossible_apres_l_ouverture(self):
        self.remplir()
        self.poster("soumission")
        self.election.statut = Election.Statut.VOTE_OUVERT
        self.election.save()
        self.client.force_login(self.admin)
        self.poster("validation", {"type": "candidature", "pk": self.liste.pk, "action": "valider"})
        self.liste.refresh_from_db()
        self.assertEqual(self.liste.statut, "soumise")
