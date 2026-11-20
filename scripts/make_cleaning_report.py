#!/usr/bin/env python3
"""
Genere le PDF methodologie du nettoyage des deux datasets (Velib' + Meteo).

Sortie : docs/nettoyage_methodologie.pdf
Chaque etape de nettoyage y est expliquee : probleme constate (chiffres reels),
traitement applique, et JUSTIFICATION du choix.

Dependance : reportlab.
"""

from pathlib import Path
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT = PROJECT_ROOT / "docs" / "nettoyage_methodologie.pdf"

# --- Palette ---
NAVY = colors.HexColor("#1b2a4a")
BLUE = colors.HexColor("#2d6cdf")
LIGHT = colors.HexColor("#eef3fb")
GREY = colors.HexColor("#5a6472")
GREEN = colors.HexColor("#1a7f52")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=NAVY, fontSize=17,
                    spaceAfter=6, spaceBefore=4)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=BLUE, fontSize=13,
                    spaceAfter=4, spaceBefore=10)
BODY = ParagraphStyle("BODY", parent=styles["Normal"], fontSize=9.5, leading=13,
                      alignment=TA_LEFT, textColor=colors.HexColor("#1c2430"))
SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=8.5, textColor=GREY)
CELL = ParagraphStyle("CELL", parent=BODY, fontSize=8.3, leading=11)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")
CELLH = ParagraphStyle("CELLH", parent=CELL, fontName="Helvetica-Bold",
                       textColor=colors.white)
TITLE = ParagraphStyle("TITLE", parent=styles["Title"], textColor=NAVY, fontSize=24,
                       spaceAfter=2)
SUB = ParagraphStyle("SUB", parent=styles["Normal"], textColor=GREY, fontSize=11,
                     alignment=TA_LEFT, spaceAfter=2)


def steps_table(rows):
    """rows: liste de (num, probleme, traitement, justification)."""
    header = [Paragraph("#", CELLH), Paragraph("Probleme constate", CELLH),
              Paragraph("Traitement applique", CELLH), Paragraph("Justification", CELLH)]
    data = [header]
    for num, prob, trait, just in rows:
        data.append([
            Paragraph(str(num), CELLB),
            Paragraph(prob, CELL),
            Paragraph(trait, CELL),
            Paragraph(just, CELL),
        ])
    t = Table(data, colWidths=[8*mm, 48*mm, 48*mm, 56*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c7d2e4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def kv_table(rows, c0=colors.white):
    data = [[Paragraph(k, CELLB), Paragraph(v, CELL)] for k, v in rows]
    t = Table(data, colWidths=[70*mm, 90*mm])
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c7d2e4")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def ba_table(rows):
    """Bilan avant/apres : (aspect, avant, apres)."""
    header = [Paragraph("Aspect", CELLH), Paragraph("Avant", CELLH), Paragraph("Apres nettoyage", CELLH)]
    data = [header]
    for a, b, c in rows:
        data.append([Paragraph(a, CELLB), Paragraph(b, CELL), Paragraph(c, CELL)])
    t = Table(data, colWidths=[55*mm, 48*mm, 57*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c7d2e4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def qa(story, q, a):
    story.append(Paragraph("Q. " + q, ParagraphStyle("Q", parent=BODY,
                 fontName="Helvetica-Bold", textColor=NAVY, spaceBefore=6)))
    story.append(Paragraph("R. " + a, BODY))


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=18*mm, rightMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm,
                            title="Nettoyage des donnees - Velib x Meteo",
                            author="Projet velib-meteo")
    S = []

    # ---------- Page de garde ----------
    S.append(Spacer(1, 10))
    S.append(Paragraph("Nettoyage des donnees", TITLE))
    S.append(Paragraph("Projet Velib' &times; Meteo &mdash; Phase 1 : preparation des donnees", SUB))
    S.append(Spacer(1, 4))
    S.append(HRFlowable(width="100%", thickness=1.2, color=BLUE))
    S.append(Spacer(1, 8))
    S.append(Paragraph(
        "Ce document decrit, etape par etape, le nettoyage des deux jeux de donnees du projet, "
        "et <b>justifie chaque choix methodologique</b>. Il couvre les deux datasets : la "
        "disponibilite Velib' en temps reel (Open Data Paris) et les observations meteorologiques "
        "des stations francaises (API Meteo-France DPObs).", BODY))
    S.append(Spacer(1, 8))

    S.append(Paragraph("Trois principes directeurs", H2))
    S.append(kv_table([
        ("1. Nettoyage non destructif",
         "Les fichiers bruts (data/raw/) ne sont jamais modifies. Le nettoyage produit de "
         "nouveaux fichiers (data/clean/), ce qui garantit la tracabilite et la reproductibilite."),
        ("2. Aucune invention de donnee",
         "On ne remplace jamais une valeur manquante par une valeur inventee (moyenne, 0...). "
         "Une donnee absente reste absente (NULL)."),
        ("3. Tout choix est justifie par un chiffre",
         "Chaque suppression ou conversion s'appuie sur un constat mesure sur les donnees "
         "reelles, pas sur une supposition."),
    ]))
    S.append(Spacer(1, 6))
    S.append(Paragraph("Scripts correspondants : <b>scripts/clean_velib.py</b> et "
                       "<b>scripts/clean_meteo.py</b> (bibliotheque standard Python uniquement, "
                       "donc reproductibles sans installation).", SMALL))

    # ---------- Dataset 1 : Velib ----------
    S.append(PageBreak())
    S.append(Paragraph("1. Dataset Velib' (disponibilite temps reel)", H1))
    S.append(Paragraph(
        "Source : API Open Data Paris (dataset <i>velib-disponibilite-en-temps-reel</i>). "
        "1520 stations, 15 colonnes, separateur point-virgule. Diagnostic prealable : "
        "aucun doublon de station, et la relation <i>numbikesavailable = mechanical + ebike</i> "
        "est verifiee sur 100 % des lignes &mdash; le fichier est donc deja coherent sur le fond.", BODY))
    S.append(Spacer(1, 6))
    S.append(steps_table([
        (1,
         "Le fichier commence par un BOM UTF-8 (marqueur d'octets invisible) qui se colle au nom "
         "de la 1re colonne.",
         "Lecture en encodage <b>utf-8-sig</b>, qui retire ce marqueur.",
         "Sans cela, la colonne s'appelle &laquo;&#8239;&lt;BOM&gt;stationcode&#8239;&raquo; et toute "
         "requete sur <i>stationcode</i> echoue silencieusement."),
        (2,
         "La colonne <i>coordonnees_geo</i> contient deux valeurs dans une seule cellule "
         "(&laquo; lat, lon &raquo;).",
         "Separation en deux colonnes numeriques <b>latitude</b> et <b>longitude</b>.",
         "Regle d'atomicite (1re forme normale) : une cellule = une valeur. Indispensable pour "
         "les calculs de distance et les jointures geographiques en SQL."),
        (3,
         "Les champs <i>is_installed</i>, <i>is_renting</i>, <i>is_returning</i> valent "
         "&laquo; OUI &raquo; / &laquo; NON &raquo; (texte).",
         "Conversion en <b>booleen 0/1</b>.",
         "Un booleen se stocke et se filtre plus efficacement qu'une chaine, et evite les "
         "variantes de casse (&laquo; Oui &raquo;, &laquo; oui &raquo;...)."),
        (4,
         "La colonne <i>station_opening_hours</i> est <b>vide sur 100 %</b> des 1520 lignes.",
         "Suppression de la colonne.",
         "Une colonne entierement vide n'apporte aucune information et alourdit le schema."),
        (5,
         "Colonnes numeriques stockees comme du texte ; dates au format variable.",
         "Typage explicite des entiers (capacity, numbikesavailable...) et normalisation de "
         "<i>duedate</i> en ISO 8601.",
         "Garantit que les agregats SQL (SUM, AVG) et les comparaisons de dates fonctionnent."),
        (6,
         "<b>15 stations</b> presentent capacity &lt; velos + bornes (total superieur a la "
         "capacite affichee) ; 3 stations ont capacity = 0.",
         "Anomalies <b>journalisees mais conservees</b> (pas de correction).",
         "Ce sont des etats transitoires reels renvoyes par l'API a l'instant T. Les corriger "
         "serait inventer une donnee ; on les signale pour les filtrer au besoin lors de l'analyse."),
    ]))

    # ---------- Dataset 2 : Meteo ----------
    S.append(PageBreak())
    S.append(Paragraph("2. Dataset Meteo (observations Meteo-France)", H1))
    S.append(Paragraph(
        "Source : API Meteo-France DPObs v2, endpoint <i>/station/horaire</i> appele en boucle "
        "sur toutes les stations. 2122 stations, 37 colonnes. Particularite du jeu : le reseau "
        "est <b>heterogene</b> &mdash; les stations &laquo; RADOME &raquo; (692) mesurent presque "
        "tous les parametres, les &laquo; ETENDU &raquo; (1430) souvent seulement temperature et "
        "pluie. D'ou de nombreux vides, qui sont <b>normaux</b> et non des erreurs.", BODY))
    S.append(Spacer(1, 6))
    S.append(steps_table([
        (1,
         "La colonne <i>geo_id_insee</i> est <b>identique a Id_station</b> sur 100 % des lignes "
         "(2122/2122).",
         "Suppression de <i>geo_id_insee</i>.",
         "Donnee redondante : deux colonnes porteuses de la meme information. On en garde une seule."),
        (2,
         "Les temperatures (t, td, tx, tn, temperatures du sol) sont en <b>Kelvin</b> "
         "(ex. 286,35).",
         "Conversion en <b>degres Celsius</b> : C = K &minus; 273,15 (ex. 13,2 &deg;C).",
         "Le Celsius est l'unite d'usage pour l'analyse et la lecture ; evite une conversion "
         "repetee dans chaque requete."),
        (3,
         "Les pressions (pres, pmer) sont en <b>Pascals</b> (ex. 101320).",
         "Conversion en <b>hectopascals</b> : hPa = Pa / 100 (ex. 1013,2 hPa).",
         "Le hPa est l'unite meteorologique standard (pression de reference &asymp; 1013 hPa)."),
        (4,
         "La colonne <i>temp_c</i> (ajoutee a la collecte) double la colonne <i>t</i>.",
         "Suppression de <i>temp_c</i>.",
         "Une fois <i>t</i> converti en Celsius, <i>temp_c</i> devient redondante."),
        (5,
         "<b>25 stations</b> ne renvoient aucune mesure exploitable (ni temperature, ni pluie) : "
         "seulement une identite.",
         "Suppression de ces 25 lignes.",
         "Une ligne sans aucune mesure n'apporte rien a une analyse meteo et fausserait les "
         "comptages de completude."),
        (6,
         "Nombreuses valeurs manquantes (vent, humidite ~60 % ; sol, nebulosite >90 %).",
         "Valeurs <b>conservees a NULL</b>, sans imputation.",
         "Le vide signifie &laquo; la station ne mesure pas ce parametre &raquo;. Remplacer par "
         "une moyenne ou 0 creerait de fausses observations. Les colonnes concernees seront "
         "declarees NULL-ables en SQL."),
        (7,
         "Noms de colonnes a casse mixte (Id_station, Nom_usuel).",
         "Homogeneisation en <b>minuscules snake_case</b> (id_station, nom_usuel).",
         "Convention de nommage coherente pour toutes les tables SQL du projet."),
    ]))
    S.append(Spacer(1, 6))
    S.append(Paragraph(
        "<b>Limite connue, documentee et non corrigee :</b> l'API renvoie pour chaque station "
        "l'observation la plus proche de l'heure demandee. La majorite des stations sont donc "
        "a la meme heure, mais quelques-unes renvoient une mesure plus ancienne (jusqu'a 23 "
        "heures de validite distinctes dans le lot). C'est inherent a la source ; on le signale "
        "pour en tenir compte lors de la jointure temporelle avec les Velib'.", SMALL))

    # ---------- Bilan ----------
    S.append(PageBreak())
    S.append(Paragraph("3. Bilan avant / apres", H1))
    S.append(Paragraph("Dataset Velib'", H2))
    S.append(ba_table([
        ("Lignes", "1520", "1520 (aucune supprimee)"),
        ("Colonnes", "15", "15 (+latitude, +longitude ; &minus;coordonnees_geo, &minus;station_opening_hours)"),
        ("Coordonnees", "1 colonne texte &laquo; lat, lon &raquo;", "2 colonnes numeriques"),
        ("Booleens", "OUI / NON (texte)", "0 / 1"),
        ("Colonne vide", "station_opening_hours (100 % vide)", "supprimee"),
    ]))
    S.append(Spacer(1, 8))
    S.append(Paragraph("Dataset Meteo", H2))
    S.append(ba_table([
        ("Lignes", "2122", "2097 (&minus;25 sans mesure)"),
        ("Colonnes", "37", "35 (&minus;geo_id_insee, &minus;temp_c)"),
        ("Temperatures", "Kelvin", "degres Celsius"),
        ("Pressions", "Pascals", "hectopascals"),
        ("Valeurs manquantes", "vides heterogenes", "conservees a NULL (non imputees)"),
        ("Noms de colonnes", "casse mixte", "snake_case minuscule"),
    ]))
    S.append(Spacer(1, 10))
    S.append(Paragraph("Fichiers produits", H2))
    S.append(kv_table([
        ("data/clean/velib_clean.csv", "1520 lignes x 15 colonnes"),
        ("data/clean/meteo_clean.csv", "2097 lignes x 35 colonnes"),
    ]))

    # ---------- Anticipation des questions ----------
    S.append(PageBreak())
    S.append(Paragraph("4. Reponses aux questions attendues", H1))
    S.append(Paragraph(
        "Cette section anticipe les questions de methode sur les choix de nettoyage.", BODY))
    S.append(Spacer(1, 4))
    qa(S, "Pourquoi ne pas avoir supprime les colonnes meteo tres vides (>90 %) ?",
       "Parce que ces vides ne sont pas des erreurs : la donnee existe reellement pour les "
       "stations equipees (RADOME). Supprimer la colonne ferait perdre une information valide "
       "pour ces stations. On conserve la colonne et on la declare NULL-able.")
    qa(S, "Pourquoi conserver les 15 stations Velib' incoherentes (capacity < velos+bornes) ?",
       "Ce sont des etats reels et transitoires de l'instant de collecte, pas des fautes de "
       "saisie. Les corriger reviendrait a fabriquer une capacite. On les documente pour "
       "pouvoir les exclure a l'analyse si besoin, mais on ne denature pas la source.")
    qa(S, "Pourquoi supprimer 25 lignes meteo alors qu'on garde les NULL ailleurs ?",
       "Difference de nature : une colonne NULL sur une ligne par ailleurs utile reste "
       "exploitable ; une ligne SANS AUCUNE mesure (ni temperature ni pluie) n'apporte qu'une "
       "identite de station, inutilisable pour une analyse meteo.")
    qa(S, "Pourquoi convertir Kelvin -> Celsius et Pa -> hPa a l'etape nettoyage et non en SQL ?",
       "Pour que le fichier propre soit directement lisible et analysable, et pour ne pas "
       "repeter la meme conversion dans chaque requete (source d'erreurs). La donnee brute en "
       "Kelvin reste disponible dans data/raw/ pour tracabilite.")
    qa(S, "Les deux tables se joignent-elles sur la station ?",
       "Non : les stations Velib' et les stations meteo sont des lieux differents. La jointure "
       "se fait sur le <b>temps</b> (duedate cote Velib', validity_time cote meteo, arrondis a "
       "l'heure), eventuellement completee par une proximite geographique.")

    S.append(Spacer(1, 14))
    S.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#c7d2e4")))
    S.append(Paragraph(
        f"Projet velib-meteo &mdash; Phase 1 (nettoyage). Document genere le {date.today():%d/%m/%Y}. "
        "Prochaine phase : modelisation et import SQL.", SMALL))

    doc.build(S)
    print(f"[OK] PDF genere -> {OUT}")


if __name__ == "__main__":
    build()
