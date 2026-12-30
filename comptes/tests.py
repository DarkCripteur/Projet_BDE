import re

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Utilisateur

MOT_DE_PASSE = "Baobab-2026"


def creer_compte(matricule, role=Utilisateur.Role.ETUDIANT, mot_de_passe=MOT_DE_PASSE, **champs):
    return Utilisateur.objects.create_user(
        username=matricule, matricule=matricule, password=mot_de_passe, role=role, **champs
    )


class ConnexionTests(TestCase):
    def se_connecter(self, identifiant, mot_de_passe=MOT_DE_PASSE, **champs):
        return self.client.post(
            reverse("comptes:connexion"),
            {"username": identifiant, "password": mot_de_passe, **champs},
        )

    def test_chaque_role_arrive_dans_son_espace(self):
        for matricule, role, page in (
            ("A1", "admin", "admin:index"),
            ("D1", "directeur", "campagnes:tableau_bord"),
            ("E1", "etudiant", "elections:accueil"),
        ):
            creer_compte(matricule, role)
            self.assertRedirects(self.se_connecter(matricule), reverse(page))
            self.client.logout()

    def test_connexion_par_email(self):
        creer_compte("E1", email="awa@dit.sn")
        self.assertRedirects(self.se_connecter("AWA@dit.sn"), reverse("elections:accueil"))

    def test_email_partage_refuse(self):
        creer_compte("E1", email="awa@dit.sn")
        creer_compte("E2", email="awa@dit.sn")
        self.assertEqual(self.se_connecter("awa@dit.sn").status_code, 200)

    def test_se_souvenir_de_moi(self):
        creer_compte("E1")
        self.se_connecter("E1")
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        self.se_connecter("E1", se_souvenir="on")
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_mauvais_mot_de_passe_affiche_un_message(self):
        creer_compte("E1")
        self.assertContains(self.se_connecter("E1", "faux"), "mot de passe incorrect")

    def test_compte_desactive_refuse(self):
        creer_compte("E1", is_active=False)
        self.assertEqual(self.se_connecter("E1").status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_mot_de_passe_egal_au_matricule_a_changer(self):
        creer_compte("E1", mot_de_passe="E1")
        self.assertRedirects(self.se_connecter("E1", "E1"), reverse("comptes:mot_de_passe"))

    def test_mot_de_passe_oublie(self):
        creer_compte("E1", email="awa@dit.sn")
        self.client.post(reverse("comptes:oubli"), {"email": "awa@dit.sn"})
        lien = re.search(r"https?://[^/]+(/\S+)", mail.outbox[0].body)[1]
        page = self.client.get(lien, follow=True)
        nouveau = {"new_password1": "Teranga-2027", "new_password2": "Teranga-2027"}
        self.client.post(page.request["PATH_INFO"], nouveau)
        self.assertRedirects(self.se_connecter("E1", "Teranga-2027"), reverse("elections:accueil"))


class ProfilTests(TestCase):
    donnees = {"first_name": "Autre", "last_name": "Nom", "email": "nouveau@dit.sn"}

    def test_un_etudiant_change_son_email_mais_pas_son_nom(self):
        etudiant = creer_compte("E1", last_name="Diop")
        self.client.force_login(etudiant)
        self.client.post(reverse("comptes:profil"), self.donnees)
        etudiant.refresh_from_db()
        self.assertEqual((etudiant.last_name, etudiant.email), ("Diop", "nouveau@dit.sn"))

    def test_email_deja_pris(self):
        creer_compte("E2", email="nouveau@dit.sn")
        self.client.force_login(creer_compte("E1"))
        reponse = self.client.post(reverse("comptes:profil"), self.donnees)
        self.assertContains(reponse, "utilise deja cette adresse")


class AdministrationTests(TestCase):
    nouveau = {
        "matricule": "D1",
        "first_name": "Awa",
        "last_name": "Diop",
        "email": "awa@dit.sn",
        "filiere": "",
        "role": "directeur",
        "password1": "Provisoire-2026",
        "password2": "Provisoire-2026",
    }

    def test_role_admin_ouvre_l_admin_de_django(self):
        admin = creer_compte("A1", Utilisateur.Role.ADMIN)
        self.assertTrue(admin.is_staff and admin.is_superuser)
        superutilisateur = Utilisateur.objects.create_superuser("chef", password=MOT_DE_PASSE)
        self.assertEqual(superutilisateur.role, Utilisateur.Role.ADMIN)

    def test_admin_ferme_aux_autres(self):
        page = reverse("admin:index")
        self.assertRedirects(
            self.client.get(page, follow=True), f"{reverse('comptes:connexion')}?next={page}"
        )
        for matricule, role in (("E1", "etudiant"), ("D1", "directeur")):
            self.client.force_login(creer_compte(matricule, role))
            self.assertEqual(self.client.get(page, follow=True).status_code, 403)

    def test_creation_d_un_directeur(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.client.post(reverse("admin:comptes_utilisateur_add"), self.nouveau)
        directeur = Utilisateur.objects.get(matricule="D1")
        self.assertEqual((directeur.username, directeur.role), ("D1", "directeur"))
        self.assertFalse(directeur.is_staff)
        self.assertTrue(directeur.check_password("Provisoire-2026"))

    def test_quitter_le_role_admin_retire_l_acces(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        autre = creer_compte("A2", Utilisateur.Role.ADMIN)
        self.client.post(
            reverse("admin:comptes_utilisateur_change", args=[autre.pk]),
            {"matricule": "A2", "username": "A2", "role": "etudiant", "is_active": "on"},
        )
        autre.refresh_from_db()
        self.assertEqual(autre.role, "etudiant")
        self.assertFalse(autre.is_staff or autre.is_superuser)


class NavigationTests(TestCase):
    def test_le_site_public_reste_accessible_une_fois_connecte(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.assertContains(self.client.get(reverse("admin:index")), 'href="/"')
        self.assertTemplateUsed(self.client.get(reverse("accueil")), "accueil.html")

    def test_mon_espace_suit_le_role(self):
        for role, espace in (
            ("admin", "admin:index"),
            ("directeur", "campagnes:tableau_bord"),
            ("etudiant", "elections:accueil"),
        ):
            self.client.force_login(creer_compte(role, role))
            self.assertRedirects(self.client.get(reverse("mon_espace")), reverse(espace))


class IdentifiantDeConnexionTests(TestCase):
    def test_identifiant_matricule_ou_email_sans_tenir_compte_des_majuscules(self):
        Utilisateur.objects.create_user(
            "etu.test", email="etu@dit.sn", password=MOT_DE_PASSE, matricule="DIT-77"
        )
        for saisie in ("etu.test", "ETU.test", "DIT-77", "dit-77", "etu@dit.sn"):
            with self.subTest(saisie=saisie):
                self.assertTrue(self.client.login(username=saisie, password=MOT_DE_PASSE))
