from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook

from comptes.models import Utilisateur
from comptes.tests import creer_compte

from .forms import ElectionForm
from .importation import importer_etudiants
from .models import Election

Statut = Election.Statut


def creer_election(statut=Statut.PREPARATION, debut_vote=-1, fin_vote=1):
    """Les heures du vote sont donnees par rapport a maintenant."""
    maintenant = timezone.now()
    return Election.objects.create(
        titre="Election du BDE",
        annee_universitaire="2026-2027",
        debut_campagne=maintenant - timedelta(days=20),
        fin_campagne=maintenant - timedelta(days=10),
        debut_vote=maintenant + timedelta(hours=debut_vote),
        fin_vote=maintenant + timedelta(hours=fin_vote),
        statut=statut,
    )


class EtapesTests(TestCase):
    def setUp(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))

    def passer_a(self, election, statut):
        self.client.post(reverse("elections:changer_etape", args=[election.pk, statut]))
        election.refresh_from_db()
        return election.statut

    def test_parcours_normal(self):
        election = creer_election()
        election.inscriptions.create(electeur=creer_compte("E1"))
        for statut in (Statut.CAMPAGNE, Statut.VOTE_OUVERT, Statut.CLOTURE):
            self.assertEqual(self.passer_a(election, statut), statut)

    def test_impossible_de_sauter_ou_de_revenir(self):
        self.assertEqual(self.passer_a(creer_election(), Statut.CLOTURE), Statut.PREPARATION)
        cloturee = creer_election(Statut.CLOTURE)
        self.assertEqual(self.passer_a(cloturee, Statut.VOTE_OUVERT), Statut.CLOTURE)

    def test_publication_reservee_aux_resultats(self):
        self.assertEqual(self.passer_a(creer_election(Statut.CLOTURE), Statut.PUBLIE), "cloture")

    def test_pas_d_ouverture_hors_plage_horaire(self):
        election = creer_election(Statut.CAMPAGNE, debut_vote=2, fin_vote=5)
        election.inscriptions.create(electeur=creer_compte("E1"))
        self.assertEqual(self.passer_a(election, Statut.VOTE_OUVERT), Statut.CAMPAGNE)

    def test_pas_d_ouverture_sans_electeur(self):
        election = creer_election(Statut.CAMPAGNE)
        self.assertEqual(self.passer_a(election, Statut.VOTE_OUVERT), Statut.CAMPAGNE)

    def test_calendrier_fige_apres_ouverture(self):
        election = creer_election(Statut.VOTE_OUVERT)
        adresse = reverse("admin:elections_election_change", args=[election.pk])
        reponse = self.client.post(adresse, CalendrierTests.donnees | {"titre": "Change"})
        self.assertEqual(reponse.status_code, 403)
        election.refresh_from_db()
        self.assertEqual(election.titre, "Election du BDE")

    def test_un_simple_lien_ne_change_rien(self):
        adresse = reverse("elections:changer_etape", args=[creer_election().pk, "campagne"])
        self.assertEqual(self.client.get(adresse).status_code, 405)


class PlageHoraireTests(TestCase):
    """Regle R3."""

    def test_vote_possible_seulement_ouvert_et_a_l_heure(self):
        self.assertTrue(creer_election(Statut.VOTE_OUVERT).vote_possible)
        self.assertFalse(creer_election(Statut.CAMPAGNE).vote_possible)
        self.assertFalse(creer_election(Statut.VOTE_OUVERT, -5, -1).vote_possible)
        self.assertFalse(creer_election(Statut.VOTE_OUVERT, 1, 5).vote_possible)


class AccesTests(TestCase):
    def test_actions_interdites_aux_autres_roles(self):
        election = creer_election()
        adresses = [
            reverse("elections:importer", args=[election.pk]),
            reverse("elections:inscrire_etudiants", args=[election.pk]),
            reverse("elections:changer_etape", args=[election.pk, "campagne"]),
        ]
        for matricule, role in (("E1", "etudiant"), ("D1", "directeur")):
            self.client.force_login(creer_compte(matricule, role))
            for adresse in adresses:
                self.assertEqual(self.client.post(adresse).status_code, 404, adresse)
        self.client.logout()
        for adresse in adresses:
            self.assertEqual(self.client.post(adresse).status_code, 404, adresse)

    def test_election_en_preparation_invisible_pour_les_etudiants(self):
        creer_election()
        self.client.force_login(creer_compte("E1"))
        reponse = self.client.get(reverse("elections:accueil"))
        self.assertContains(reponse, "Aucune election en cours")

    def test_pages_a_chaque_etape(self):
        admin, etudiant = creer_compte("A1", Utilisateur.Role.ADMIN), creer_compte("E1")
        for statut in Statut.values:
            election = creer_election(statut)
            election.inscriptions.create(electeur=etudiant)
            self.client.force_login(admin)
            for adresse in (
                reverse("admin:index"),
                reverse("admin:elections_election_changelist"),
                reverse("admin:elections_election_change", args=[election.pk]),
                reverse("admin:elections_inscriptionelectorale_changelist"),
                reverse("elections:importer", args=[election.pk]),
            ):
                self.assertEqual(self.client.get(adresse).status_code, 200, adresse)
            self.client.force_login(etudiant)
            self.assertEqual(self.client.get(reverse("elections:accueil")).status_code, 200)

    def test_un_votant_ne_s_efface_pas(self):
        """Effacer puis reinscrire un votant lui permettrait de voter deux fois."""
        etudiant = creer_compte("E1")
        inscription = creer_election(Statut.VOTE_OUVERT).inscriptions.create(
            electeur=etudiant, a_vote=True
        )
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        for adresse in (
            reverse("admin:elections_inscriptionelectorale_delete", args=[inscription.pk]),
            reverse("admin:comptes_utilisateur_delete", args=[etudiant.pk]),
        ):
            self.assertEqual(self.client.post(adresse, {"post": "yes"}).status_code, 403)


class CalendrierTests(TestCase):
    donnees = {
        "titre": "Election du BDE",
        "annee_universitaire": "2026-2027",
        "debut_campagne": "2027-01-04T08:00",
        "fin_campagne": "2027-01-15T18:00",
        "debut_vote": "2027-01-20T08:00",
        "fin_vote": "2027-01-20T18:00",
    }

    def test_calendrier_valide(self):
        self.assertTrue(ElectionForm(self.donnees).is_valid())

    def test_creation_dans_l_admin(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.client.post(reverse("admin:elections_election_add"), self.donnees)
        election = Election.objects.get()
        self.assertEqual(election.statut, Statut.PREPARATION)
        self.assertEqual(timezone.localtime(election.debut_vote).hour, 8)

    def test_creation_et_liste(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.assertEqual(self.client.get(reverse("elections:creer")).status_code, 200)
        reponse = self.client.post(reverse("elections:creer"), self.donnees, follow=True)
        self.assertRedirects(reponse, reverse("elections:liste"))
        self.assertContains(reponse, "Election du BDE (2026-2027)")
        invalide = self.donnees | {"fin_vote": "2027-01-20T07:00"}
        self.client.post(reverse("elections:creer"), invalide)
        self.assertEqual(Election.objects.count(), 1)

    def test_debut_avant_fin(self):
        for champ, valeur in (
            ("fin_campagne", "2027-01-03T08:00"),
            ("fin_vote", "2027-01-20T07:00"),
            ("debut_vote", "2027-01-10T08:00"),
            ("annee_universitaire", "2026-2029"),
        ):
            self.assertIn(champ, ElectionForm(self.donnees | {champ: valeur}).errors)


class ImportTests(TestCase):
    def setUp(self):
        self.election = creer_election()

    def importer(self, contenu, nom="etudiants.csv", encodage="utf-8"):
        if isinstance(contenu, str):
            contenu = contenu.encode(encodage)
        return importer_etudiants(SimpleUploadedFile(nom, contenu), self.election)

    def test_csv_avec_rapport_d_erreurs(self):
        bilan = self.importer(
            "Matricule;Nom;Prénom;E-mail;Filière\n"
            "M1;Diop;Awa;awa@example.com;Big Data\n"
            ";Sans matricule;;;\n"
            "M2;Fall;Omar;pas-un-email;\n"
        )
        self.assertEqual((bilan["crees"], bilan["inscrits"]), (1, 1))
        self.assertEqual(len(bilan["erreurs"]), 2)
        self.assertTrue(bilan["erreurs"][0].startswith("Ligne 3"))
        awa = Utilisateur.objects.get(matricule="M1")
        self.assertEqual((awa.email, awa.filiere), ("awa@example.com", "Big Data"))

    def test_matricule_existant_non_duplique(self):
        self.importer("matricule,nom\nM1,Diop\n")
        bilan = self.importer("matricule,nom\nM1,Diop\n")
        self.assertEqual((bilan["crees"], bilan["deja_inscrits"]), (0, 1))
        self.assertEqual(Utilisateur.objects.filter(matricule="M1").count(), 1)

    def test_excel(self):
        classeur = Workbook()
        classeur.active.append(["matricule", "nom"])
        classeur.active.append([2026001, "Diop"])
        fichier = BytesIO()
        classeur.save(fichier)
        self.assertEqual(self.importer(fichier.getvalue(), "liste.xlsx")["crees"], 1)
        self.assertEqual(self.importer(fichier.getvalue(), "liste.xlsm")["deja_inscrits"], 1)
        self.assertTrue(Utilisateur.objects.filter(matricule="2026001").exists())

    def test_csv_enregistre_par_excel_en_francais(self):
        self.importer("matricule;nom;prénom\nM1;Guèye;Aïda\n", encodage="cp1252")
        self.assertEqual(Utilisateur.objects.get(matricule="M1").last_name, "Guèye")

    def test_un_directeur_n_est_pas_inscrit(self):
        creer_compte("D1", Utilisateur.Role.DIRECTEUR)
        self.assertEqual(len(self.importer("matricule,nom\nD1,Sow\n")["erreurs"]), 1)
        self.assertFalse(self.election.inscriptions.exists())

    def test_fichiers_invalides_affichent_une_erreur(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        adresse = reverse("elections:importer", args=[self.election.pk])
        fichiers = (("a.txt", b"x"), ("a.csv", b""), ("a.csv", b"nom\nA"), ("a.xlsx", b"x"))
        for nom, contenu in fichiers:
            fichier = SimpleUploadedFile(nom, contenu)
            reponse = self.client.post(adresse, {"fichier": fichier})
            self.assertTrue(reponse.context["form"].errors, nom)

    def test_liste_electorale_figee_apres_la_cloture(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        creer_compte("E1")
        election = creer_election(Statut.CLOTURE)
        self.client.post(reverse("elections:inscrire_etudiants", args=[election.pk]))
        self.client.post(
            reverse("elections:importer", args=[election.pk]),
            {"fichier": SimpleUploadedFile("a.csv", b"matricule,nom\nM1,Diop\n")},
        )
        self.assertFalse(election.inscriptions.exists())


class ListeElectoraleTests(TestCase):
    def test_inscription_groupee_et_recherche(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        creer_compte("M100")
        creer_compte("M200")
        election = creer_election()
        self.client.post(reverse("elections:inscrire_etudiants", args=[election.pk]))
        self.client.post(reverse("elections:inscrire_etudiants", args=[election.pk]))
        self.assertEqual(election.inscriptions.count(), 2)

        page = reverse("admin:elections_inscriptionelectorale_changelist")
        reponse = self.client.get(page, {"q": "M1"})
        self.assertContains(reponse, "M100")
        self.assertNotContains(reponse, "M200")
