"""Export des resultats en PDF et en Excel."""

from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TYPE_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TYPE_PDF = "application/pdf"


def exporter_excel(resultats):
    """Cree le fichier Excel des resultats."""
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Resultats"

    feuille.append([_titre(resultats)])
    feuille.append([_mention(resultats)])
    feuille.append([])
    feuille.append(["Liste candidate", "Voix", "% des bulletins"])
    for nom, voix, pourcentage in _lignes(resultats):
        feuille.append([nom, voix, pourcentage / 100])
        feuille.cell(feuille.max_row, 3).number_format = "0.00%"

    feuille.append([])
    for libelle, valeur in _synthese(resultats):
        feuille.append([libelle, valeur])
    feuille.append(["Participation", resultats["participation"] / 100])
    feuille.cell(feuille.max_row, 2).number_format = "0.00%"

    # Un texte qui commence par « = » ne doit jamais devenir une formule.
    for ligne in feuille.iter_rows():
        for cellule in ligne:
            if cellule.data_type == "f":
                cellule.data_type = "s"

    feuille["A1"].font = Font(bold=True, size=14)
    for cellule in feuille[4]:
        cellule.font = Font(bold=True)
        cellule.alignment = Alignment(horizontal="center")
    feuille.column_dimensions["A"].width = 42
    feuille.column_dimensions["B"].width = 16
    feuille.column_dimensions["C"].width = 18

    sortie = BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()


def exporter_pdf(resultats):
    """Cree le fichier PDF des resultats."""
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.midnightblue

    lignes = [["Liste candidate", "Voix", "% des bulletins"]]
    for nom, voix, pourcentage in _lignes(resultats):
        # escape : un nom contenant « < » ou « & » ne casse pas le document.
        nom_affiche = Paragraph(escape(nom), styles["Normal"])
        lignes.append([nom_affiche, voix, _pourcentage(pourcentage)])

    tableau = Table(lignes, colWidths=[270, 90, 130], repeatRows=1)
    tableau.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.midnightblue),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.lightgrey),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    contenu = [
        Paragraph(escape(_titre(resultats)), styles["Title"]),
        Paragraph(escape(_mention(resultats)), styles["Normal"]),
        Spacer(1, 20),
        tableau,
        Spacer(1, 20),
    ]
    synthese = [*_synthese(resultats), ("Participation", _pourcentage(resultats["participation"]))]
    for libelle, valeur in synthese:
        contenu.append(Paragraph(f"{libelle} : <b>{valeur}</b>", styles["Normal"]))

    sortie = BytesIO()
    SimpleDocTemplate(sortie, pagesize=A4, title=_titre(resultats), author="BDE-Vote").build(
        contenu
    )
    return sortie.getvalue()


def _titre(resultats):
    """Titre du document."""
    election = resultats["election"]
    return f"{election.titre} {election.annee_universitaire}"


def _mention(resultats):
    """Precise si les resultats sont officiels."""
    est_publie = resultats["election"].statut == "publie"
    etat = "Resultats officiels" if est_publie else "Resultats non publies, usage interne"
    return f"{etat}. Document edite le {timezone.localtime():%d/%m/%Y a %H:%M}."


def _lignes(resultats):
    """Les listes puis les votes blancs, dans l'ordre de la page."""
    lignes = [(liste["nom"], liste["voix"], liste["pourcentage"]) for liste in resultats["listes"]]
    lignes.append(("Votes blancs", resultats["total_blancs"], resultats["pourcentage_blancs"]))
    return lignes


def _synthese(resultats):
    """Totaux affiches sous le tableau."""
    return [
        ("Inscrits", resultats["total_inscrits"]),
        ("Votants", resultats["total_votants"]),
        ("Bulletins", resultats["total_bulletins"]),
        ("Suffrages exprimes", resultats["total_exprimes"]),
    ]


def _pourcentage(valeur):
    """Ecrit 12.5 sous la forme « 12,50 % »."""
    return f"{valeur:.2f} %".replace(".", ",")
