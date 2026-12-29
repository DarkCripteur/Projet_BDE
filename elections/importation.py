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


def _norm(texte):
    texte = unicodedata.normalize("NFD", str(texte or ""))
    return texte.encode("ascii", "ignore").decode().strip().lower()


def _texte(valeur):
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur if valeur is not None else "").strip()


def _lire_lignes(fichier):
    nom = fichier.name.lower()
    if nom.endswith(".csv"):
        texte = fichier.read().decode("utf-8-sig")
        try:
            dialecte = csv.Sniffer().sniff(texte[:2048], delimiters=";,")
        except csv.Error:
            dialecte = csv.excel
        lignes = list(csv.reader(io.StringIO(texte), dialecte))
    elif nom.endswith((".xlsx", ".xlsm")):
        classeur = load_workbook(fichier, read_only=True, data_only=True)
        lignes = [list(r) for r in classeur.active.iter_rows(values_only=True)]
    else:
        raise ValueError("Format non pris en charge : utilisez un fichier .csv ou .xlsx.")

    if not lignes:
        raise ValueError("Le fichier est vide.")
    entetes = [_norm(c) for c in lignes[0]]
    manquantes = COLONNES_OBLIGATOIRES - set(entetes)
    if manquantes:
        raise ValueError("Colonnes manquantes : " + ", ".join(sorted(manquantes)))
    return [dict(zip(entetes, ligne)) for ligne in lignes[1:]]


def importer_etudiants(fichier, election):
    lignes = _lire_lignes(fichier)
    bilan = {"crees": 0, "inscrits": 0, "deja_inscrits": 0, "erreurs": []}

    with transaction.atomic():
        for numero, ligne in enumerate(lignes, start=2):
            matricule = _texte(ligne.get("matricule"))
            nom = _texte(ligne.get("nom"))
            email = _texte(ligne.get("email"))

            if not any(_texte(v) for v in ligne.values()):
                continue
            if not matricule or not nom:
                bilan["erreurs"].append(f"Ligne {numero} : matricule ou nom manquant.")
                continue
            if email:
                try:
                    validate_email(email)
                except ValidationError:
                    bilan["erreurs"].append(f"Ligne {numero} : e-mail invalide ({email}).")
                    continue
            if Utilisateur.objects.filter(username=matricule).exclude(matricule=matricule).exists():
                bilan["erreurs"].append(f"Ligne {numero} : l'identifiant {matricule} est déjà pris.")
                continue

            utilisateur, cree = Utilisateur.objects.get_or_create(
                matricule=matricule, defaults={"username": matricule}
            )
            if cree:
                utilisateur.first_name = _texte(ligne.get("prenom"))
                utilisateur.last_name = nom
                utilisateur.email = email
                utilisateur.filiere = _texte(ligne.get("filiere"))
                utilisateur.set_password(matricule)
                utilisateur.save()
                bilan["crees"] += 1

            _, nouvelle = InscriptionElectorale.objects.get_or_create(
                election=election, electeur=utilisateur
            )
            bilan["inscrits" if nouvelle else "deja_inscrits"] += 1

    return bilan