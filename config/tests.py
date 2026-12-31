from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from comptes.models import Utilisateur
from comptes.tests import MOT_DE_PASSE, creer_compte

CONNEXION = "/comptes/connexion/"


class PagesCacheesTests(TestCase):
    adresses = (
        "/admin",
        "/admin/",
        "/admin/login/",
        "/admin/comptes/utilisateur/",
        "/admin/nimporte/",
        "/resultats/admin/1/",
        "/elections/importer/1/",
        "/elections/liste/",
        "/elections/creer/",
        "/campagnes/admin/nouvelle/",
        "/campagnes/admin/validation/",
        "/campagnes/tableau-de-bord/",
        "/.env",
        "/.git/config",
        "/config/settings.py",
        "/wp-admin/",
    )

    def test_404_pour_un_visiteur_et_un_etudiant(self):
        etudiant = creer_compte("E1")
        for connecte in (False, True):
            if connecte:
                self.client.force_login(etudiant)
            temoin = self.client.get("/adresse-inconnue/").content
            for adresse in self.adresses:
                with self.subTest(adresse=adresse, connecte=connecte):
                    reponse = self.client.get(adresse)
                    self.assertEqual(reponse.status_code, 404)
                    # La page ne laisse pas deviner que l'adresse existe.
                    self.assertEqual(reponse.content, temoin)
                    self.assertEqual(self.client.post(adresse).status_code, 404)

    def test_l_administrateur_garde_son_espace(self):
        self.client.force_login(creer_compte("A1", Utilisateur.Role.ADMIN))
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertRedirects(self.client.get("/admin/login/"), "/admin/")


class LimiteDesEssaisTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        creer_compte("E1", email="awa@dit.sn")
        creer_compte("E2")

    def essayer(self, identifiant, mot_de_passe, ip="10.0.0.1", **entetes):
        donnees = {"username": identifiant, "password": mot_de_passe}
        return self.client.post(CONNEXION, donnees, REMOTE_ADDR=ip, **entetes)

    def test_blocage_apres_cinq_essais(self):
        for _ in range(5):
            self.assertContains(self.essayer("E1", "faux"), "incorrect")
        self.assertContains(self.essayer("e1", MOT_DE_PASSE), "Trop d&#x27;essais")
        # Les autres comptes et les autres adresses ne sont pas penalises.
        self.assertEqual(self.essayer("E2", MOT_DE_PASSE).status_code, 302)
        self.client.logout()
        self.assertEqual(self.essayer("E1", MOT_DE_PASSE, ip="10.0.0.2").status_code, 302)

    def test_une_reussite_remet_le_compteur_a_zero(self):
        for _ in range(2):
            for _ in range(4):
                self.essayer("E1", "faux")
            self.assertEqual(self.essayer("E1", MOT_DE_PASSE).status_code, 302)
            self.client.logout()

    def test_une_adresse_ne_peut_pas_essayer_tous_les_comptes(self):
        for numero in range(60):
            self.essayer(f"X{numero}", "faux")
        self.assertContains(self.essayer("E1", MOT_DE_PASSE), "Trop d&#x27;essais")

    @override_settings(ADRESSE_RENDER="site.test")
    def test_sur_render_l_adresse_vient_de_cloudflare(self):
        for _ in range(5):
            self.essayer("E1", "faux", HTTP_CF_CONNECTING_IP="1.1.1.1")
        reponse = self.essayer("E1", MOT_DE_PASSE, HTTP_CF_CONNECTING_IP="1.1.1.1")
        self.assertContains(reponse, "Trop d&#x27;essais")
        reponse = self.essayer("E1", MOT_DE_PASSE, HTTP_CF_CONNECTING_IP="2.2.2.2")
        self.assertEqual(reponse.status_code, 302)

    def test_mot_de_passe_oublie_limite(self):
        for _ in range(5):
            reponse = self.client.post(reverse("comptes:oubli"), {"email": "awa@dit.sn"})
            self.assertRedirects(reponse, reverse("comptes:oubli_envoye"))
        self.assertEqual(len(mail.outbox), 3)


class SessionTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_le_mot_de_passe_de_depart_bloque_le_reste_du_site(self):
        creer_compte("DIT-0001", mot_de_passe="DIT-0001")
        self.client.post(CONNEXION, {"username": "DIT-0001", "password": "DIT-0001"})
        page = reverse("comptes:mot_de_passe")
        for adresse in ("/vote/", "/mon-espace/", "/comptes/profil/"):
            self.assertRedirects(self.client.get(adresse), page)
        nouveau = {"old_password": "DIT-0001", "new_password1": "Teranga-2027"}
        self.client.post(page, nouveau | {"new_password2": "Teranga-2027"})
        self.assertEqual(self.client.get("/vote/").status_code, 200)

    def test_un_administrateur_n_est_jamais_memorise(self):
        creer_compte("A1", Utilisateur.Role.ADMIN)
        donnees = {"username": "A1", "password": MOT_DE_PASSE, "se_souvenir": "on"}
        self.client.post(CONNEXION, donnees)
        self.assertTrue(self.client.session.get_expire_at_browser_close())


class EnTetesTests(TestCase):
    def test_en_tetes_sur_toutes_les_pages(self):
        for adresse in ("/", CONNEXION, "/admin/", "/inconnue/"):
            entetes = self.client.get(adresse).headers
            self.assertIn("default-src 'none'", entetes["Content-Security-Policy"])
            self.assertEqual(entetes["X-Frame-Options"], "DENY")
            self.assertEqual(entetes["X-Content-Type-Options"], "nosniff")

    def test_les_pages_privees_ne_restent_pas_en_memoire(self):
        self.client.force_login(creer_compte("E1"))
        self.assertIn("no-store", self.client.get("/mon-espace/", follow=True)["Cache-Control"])
