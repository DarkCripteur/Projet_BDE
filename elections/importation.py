"""Import des etudiants depuis un fichier CSV ou Excel."""

import csv
import io
import unicodedata

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from openpyxl import load_workbook

from .models import InscriptionElectorale

Utilisateur = get_user_model()

COLONNES_OBLIGATOIRES = {"matricule", "nom"}


class LigneInvalide(Exception):
    """La ligne est ignoree et son erreur apparait dans le compte rendu."""


def importer_etudiants(fichier, election):
    """Cree les comptes manquants, inscrit les etudiants et renvoie un bilan."""
    lignes = _lire_lignes(fichier)
    bilan = {"crees": 0, "inscrits": 0, "deja_inscrits": 0, "erreurs": []}

    with transaction.atomic():
        # La premiere ligne du fichier contient les titres des colonnes.
        for numero, ligne in enumerate(lignes, start=2):
            if not any(ligne.values()):
                continue
            try:
                etudiant, nouveau_compte = _trouver_ou_creer(ligne)
            except LigneInvalide as erreur:
                bilan["erreurs"].append(f"Ligne {numero} : {erreur}")
                continue

            _, nouvelle_inscription = InscriptionElectorale.objects.get_or_create(
                election=election, electeur=etudiant
            )
            bilan["crees"] += nouveau_compte
            bilan["inscrits" if nouvelle_inscription else "deja_inscrits"] += 1

    return bilan


def _trouver_ou_creer(ligne):
    """Renvoie l'etudiant de la ligne, en le creant si besoin."""
    matricule = ligne.get("matricule", "")
    nom = ligne.get("nom", "")
    email = ligne.get("email", "")

    if not matricule or not nom:
        raise LigneInvalide("matricule ou nom manquant.")

    existant = Utilisateur.objects.filter(matricule=matricule).first()
    if existant:
        if not existant.est_etudiant:
            raise LigneInvalide(f"{matricule} n'est pas un compte etudiant.")
        return existant, False

    if Utilisateur.objects.filter(username=matricule).exists():
        raise LigneInvalide(f"l'identifiant {matricule} est deja pris.")

    etudiant = Utilisateur(
        username=matricule,
        matricule=matricule,
        first_name=ligne.get("prenom", ""),
        last_name=nom,
        email=email,
        filiere=ligne.get("filiere", ""),
    )
    # Mot de passe de depart : le matricule. L'etudiant est invite a le changer.
    etudiant.set_password(matricule)
    try:
        if email:
            validate_email(email)
        etudiant.clean_fields()
    except ValidationError as erreur:
        raise LigneInvalide(" ".join(erreur.messages)) from erreur
    etudiant.save()
    return etudiant, True


def _lire_lignes(fichier):
    """Lit le fichier et associe chaque valeur a sa colonne."""
    nom = fichier.name.lower()
    if nom.endswith(".csv"):
        lignes = _lire_csv(fichier.read())
    elif nom.endswith((".xlsx", ".xlsm")):
        classeur = load_workbook(fichier, read_only=True, data_only=True)
        lignes = list(classeur.active.iter_rows(values_only=True))
    else:
        raise ValueError("Format non pris en charge : utilisez un fichier .csv, .xlsx ou .xlsm.")

    if not lignes:
        raise ValueError("Le fichier est vide.")

    colonnes = [_nom_de_colonne(titre) for titre in lignes[0]]
    manquantes = COLONNES_OBLIGATOIRES - set(colonnes)
    if manquantes:
        raise ValueError("Colonnes manquantes : " + ", ".join(sorted(manquantes)) + ".")

    return [
        {colonne: _texte(valeur) for colonne, valeur in zip(colonnes, ligne)}
        for ligne in lignes[1:]
    ]


def _lire_csv(contenu):
    """Lit un CSV separe par des virgules ou des points-virgules."""
    try:
        texte = contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Excel en francais enregistre souvent ses CSV dans cet encodage.
        texte = contenu.decode("cp1252")

    try:
        format_csv = csv.Sniffer().sniff(texte[:2048], delimiters=";,")
    except csv.Error:
        format_csv = csv.excel
    return list(csv.reader(io.StringIO(texte), format_csv))


def _nom_de_colonne(titre):
    """« E-mail », « Prenom » ou « FILIERE » deviennent email, prenom, filiere."""
    sans_accents = unicodedata.normalize("NFD", str(titre or ""))
    nom = sans_accents.encode("ascii", "ignore").decode().strip().lower().replace("-", "")
    return "email" if nom == "mail" else nom


def _texte(valeur):
    """Transforme une case du fichier en texte propre."""
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur).strip()
