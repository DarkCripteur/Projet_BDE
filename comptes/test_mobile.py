"""Tests de la navigation : barre laterale et barre du bas."""

import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

Utilisateur = get_user_model()


class NavigationTests(TestCase):
    def page(self, role, adresse):
        """Ouvre une page avec un compte du role demande."""
        utilisateur, _ = Utilisateur.objects.get_or_create(username=role, role=role)
        self.client.force_login(utilisateur)
        reponse = self.client.get(adresse)
        self.assertEqual(reponse.status_code, 200)
        return reponse.content.decode()

    def test_etudiant_cinq_onglets(self):
        html = self.page("etudiant", reverse("campagnes:programmes"))
        barre = re.search(r'<nav class="barre-mobile".*?</nav>', html, re.S).group()
        self.assertEqual(
            re.findall(r"<span>(.*?)</span>", barre),
            ["Accueil", "Listes", "Vote", "Resultats", "Profil"],
        )
        self.assertEqual(barre.count("aria-current"), 1)
        self.assertNotIn("<script", html)

    def test_directeur_et_admin_ont_la_barre_laterale(self):
        for role, accueil, liens in (
            (
                "directeur",
                "campagnes:tableau_bord",
                ("campagnes:membres", "campagnes:soumission", "campagnes:historique"),
            ),
            (
                "admin",
                "admin:index",
                (
                    "admin:elections_inscriptionelectorale_changelist",
                    "admin:campagnes_programme_changelist",
                    "admin:comptes_utilisateur_changelist",
                ),
            ),
        ):
            html = self.page(role, reverse(accueil))
            menu = re.search(r'<aside popover id="menu-lateral".*?</aside>', html, re.S).group()
            for lien in (accueil, *liens, "comptes:profil", "comptes:deconnexion"):
                self.assertIn(f'"{reverse(lien)}"', menu)
            self.assertEqual(menu.count('aria-current="page"'), 1)
            self.assertIn('popovertarget="menu-lateral"', html)
            self.assertNotIn("barre-mobile", html)

    def test_le_menu_reduit_reste_reduit(self):
        case = 'aria-label="Reduire le menu" checked'
        accueil = reverse("campagnes:tableau_bord")
        self.assertNotIn(case, self.page("directeur", accueil))
        self.assertEqual(self.client.get(reverse("menu_reduit")).status_code, 204)
        self.assertIn(case, self.page("directeur", accueil))
        self.client.get(reverse("menu_ouvert"))
        self.assertNotIn(case, self.page("directeur", accueil))
