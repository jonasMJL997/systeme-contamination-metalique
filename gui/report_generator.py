"""
=============================================================================
MODULE : GÉNÉRATION DE RAPPORTS PDF
=============================================================================
Ce module génère des rapports PDF professionnels à partir des analyses
enregistrées dans la base de données.

Le rapport contient :
    - Page de titre avec informations du site et de l'étude
    - Tableau des concentrations mesurées
    - Tableau des indices calculés (IP, FC, Igéo)
    - Verdict par métal avec code couleur
    - Résumé de la contamination globale
    - Recommandations automatiques

Bibliothèque utilisée : reportlab (pip install reportlab)
=============================================================================
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
from datetime import datetime
from calculations import analyser_echantillon, resume_contamination
from norms import LISTE_METAUX, NOMS_METAUX, NORMES_SOL, NORMES_EAU

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    REPORTLAB_DISPONIBLE = True
except ImportError:
    REPORTLAB_DISPONIBLE = False


def generer_rapport_pdf(parent_window, db, analyse_id: int = None):
    """
    Point d'entrée principal pour la génération d'un rapport PDF.

    Si analyse_id est fourni, génère le rapport pour cette analyse.
    Sinon, génère un rapport global de toutes les analyses.

    Args:
        parent_window : fenêtre Tkinter parente (pour les dialogues)
        db            : instance Database
        analyse_id    : identifiant de l'analyse (ou None pour rapport global)
    """
    if not REPORTLAB_DISPONIBLE:
        messagebox.showwarning(
            "Module manquant",
            "La bibliothèque ReportLab n'est pas installée.\n\n"
            "Pour l'installer, exécutez dans le terminal :\n"
            "    pip install reportlab\n\n"
            "Puis relancez l'application.",
            parent=parent_window
        )
        return

    # Demande du chemin de sauvegarde
    chemin = filedialog.asksaveasfilename(
        parent=parent_window,
        defaultextension=".pdf",
        filetypes=[("Fichiers PDF", "*.pdf"), ("Tous les fichiers", "*.*")],
        initialfile=f"rapport_contamination_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        title="Enregistrer le rapport PDF"
    )
    if not chemin:
        return  # L'utilisateur a annulé

    try:
        if analyse_id:
            analyse = db.obtenir_analyse_par_id(analyse_id)
            if not analyse:
                messagebox.showerror("Erreur", "Analyse introuvable.", parent=parent_window)
                return
            _generer_rapport_simple(chemin, dict(analyse))
        else:
            analyses = db.obtenir_toutes_les_analyses()
            if not analyses:
                messagebox.showinfo("Aucune donnée",
                                    "Aucune analyse enregistrée.", parent=parent_window)
                return
            _generer_rapport_global(chemin, [dict(a) for a in analyses])

        messagebox.showinfo("Succès",
                            f"Rapport généré avec succès :\n{chemin}",
                            parent=parent_window)

        # Ouvrir le PDF automatiquement (Windows)
        os.startfile(chemin)

    except Exception as e:
        messagebox.showerror("Erreur de génération",
                             f"Impossible de générer le rapport :\n{str(e)}",
                             parent=parent_window)


# ===========================================================================
# RAPPORT SIMPLE (1 ANALYSE)
# ===========================================================================
def _generer_rapport_simple(chemin: str, analyse: dict):
    """Génère un rapport PDF détaillé pour une seule analyse."""
    doc = SimpleDocTemplate(chemin, pagesize=A4,
                             topMargin=1.5*cm, bottomMargin=1.5*cm,
                             leftMargin=2*cm, rightMargin=2*cm)
    styles = _obtenir_styles()
    contenu = []

    # ── En-tête institutionnel ────────────────────────────────────────────
    contenu.append(Paragraph("RAPPORT D'ANALYSE ENVIRONNEMENTALE", styles["titre_principal"]))
    contenu.append(Paragraph("Contamination Métallique des Sols et des Eaux", styles["sous_titre"]))
    contenu.append(Paragraph("Région de Likasi – République Démocratique du Congo", styles["sous_titre"]))
    contenu.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#2c3e50")))
    contenu.append(Spacer(1, 0.4*cm))

    # ── Informations de l'échantillon ─────────────────────────────────────
    contenu.append(Paragraph("INFORMATIONS DE L'ÉCHANTILLON", styles["section"]))
    info_data = [
        ["Site de prélèvement", analyse.get("nom_site", "—")],
        ["Commune", analyse.get("commune", "—")],
        ["Date de prélèvement", analyse.get("date_prelevement", "—")],
        ["Type de milieu", analyse.get("type_milieu", "—").upper()],
        ["Profondeur (cm)", str(analyse.get("profondeur_sol", "—")) if analyse.get("type_milieu") == "sol" else "N/A"],
        ["Type d'eau", str(analyse.get("type_eau", "—")) if analyse.get("type_milieu") == "eau" else "N/A"],
        ["Observateur", analyse.get("observateur", "—") or "—"],
        ["Date du rapport", datetime.now().strftime("%d/%m/%Y à %H:%M")],
    ]
    contenu.append(_tableau_info(info_data, styles))
    contenu.append(Spacer(1, 0.4*cm))

    # ── Tableau des résultats analytiques ─────────────────────────────────
    unite = "mg/kg" if analyse["type_milieu"] == "sol" else "µg/L"
    contenu.append(Paragraph(f"RÉSULTATS ANALYTIQUES ({unite})", styles["section"]))

    concs = {"Cu": analyse["Cu"], "Co": analyse["Co"], "Zn": analyse["Zn"],
             "Pb": analyse["Pb"], "As": analyse["As_val"]}
    resultats = analyser_echantillon(concs, analyse["type_milieu"])
    resume = resume_contamination(resultats)

    # Tableau des indices
    if analyse["type_milieu"] == "sol":
        entetes = ["Métal", f"Conc. ({unite})", f"Norme ({unite})", "IP", "FC", "Igéo", "Classe Igéo", "Statut"]
    else:
        entetes = ["Métal", f"Conc. ({unite})", f"Norme ({unite})", "IP", "Statut"]

    lignes = [entetes]
    for metal in LISTE_METAUX:
        if metal not in resultats:
            continue
        d = resultats[metal]
        if analyse["type_milieu"] == "sol":
            ligne = [
                NOMS_METAUX[metal],
                f"{d['concentration']:.2f}",
                f"{d['norme']:.1f}",
                f"{d['ip']:.3f}",
                f"{d.get('fc', '—'):.3f}" if "fc" in d else "—",
                f"{d.get('igeo', '—'):.3f}" if "igeo" in d else "—",
                d.get("classe_igeo", "—"),
                d["alerte_texte"],
            ]
        else:
            ligne = [
                NOMS_METAUX[metal],
                f"{d['concentration']:.2f}",
                f"{d['norme']:.1f}",
                f"{d['ip']:.3f}",
                d["alerte_texte"],
            ]
        lignes.append(ligne)

    # Coloration des cellules selon le statut
    style_tableau = _style_tableau_resultats(lignes, resultats)
    t = Table(lignes, repeatRows=1)
    t.setStyle(style_tableau)
    contenu.append(t)
    contenu.append(Spacer(1, 0.4*cm))

    # ── Résumé et diagnostic ──────────────────────────────────────────────
    contenu.append(Paragraph("DIAGNOSTIC GLOBAL", styles["section"]))
    couleur_statut = {
        "CONFORME": "#27ae60",
        "ATTENTION": "#f39c12",
        "CRITIQUE": "#e74c3c",
    }.get(resume["niveau_global"], "#7f8c8d")

    diag_style = ParagraphStyle("diag", parent=styles["corps"],
                                  textColor=colors.HexColor(couleur_statut),
                                  fontSize=13, leading=18, fontName="Helvetica-Bold")
    contenu.append(Paragraph(f"Statut : {resume['niveau_global']}", diag_style))
    contenu.append(Spacer(1, 0.2*cm))

    resume_text = (
        f"Sur les {len(LISTE_METAUX)} métaux analysés : "
        f"{resume['nb_metaux_conformes']} conformes, "
        f"{resume['nb_metaux_pollution_moderee']} en pollution modérée, "
        f"{resume['nb_metaux_pollution_elevee']} en pollution élevée. "
        f"L'IP maximum est de {resume['ip_max']:.3f} pour le {resume['metal_le_plus_pollue']}."
    )
    contenu.append(Paragraph(resume_text, styles["corps"]))
    contenu.append(Spacer(1, 0.3*cm))

    # ── Recommandations ───────────────────────────────────────────────────
    contenu.append(Paragraph("RECOMMANDATIONS", styles["section"]))
    recommandations = _generer_recommandations(resume, resultats, analyse["type_milieu"])
    for rec in recommandations:
        contenu.append(Paragraph(f"• {rec}", styles["corps"]))
    contenu.append(Spacer(1, 0.3*cm))

    # ── Pied de page ──────────────────────────────────────────────────────
    contenu.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    contenu.append(Paragraph(
        "Ce rapport a été généré automatiquement par le Système de Contrôle de la "
        "Contamination Métallique. Les normes utilisées sont celles de l'OMS (2022). "
        "Toute interprétation doit être validée par un expert en environnement.",
        styles["pied_page"]
    ))

    doc.build(contenu)


# ===========================================================================
# RAPPORT GLOBAL (TOUTES LES ANALYSES)
# ===========================================================================
def _generer_rapport_global(chemin: str, analyses: list):
    """Génère un rapport PDF récapitulatif de toutes les analyses."""
    doc = SimpleDocTemplate(chemin, pagesize=A4,
                             topMargin=1.5*cm, bottomMargin=1.5*cm,
                             leftMargin=2*cm, rightMargin=2*cm)
    styles = _obtenir_styles()
    contenu = []

    contenu.append(Paragraph("RAPPORT GLOBAL DE CONTAMINATION MÉTALLIQUE", styles["titre_principal"]))
    contenu.append(Paragraph(f"Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
                              styles["sous_titre"]))
    contenu.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#2c3e50")))
    contenu.append(Spacer(1, 0.4*cm))

    contenu.append(Paragraph(f"SYNTHÈSE DES {len(analyses)} ANALYSES", styles["section"]))

    # Tableau récapitulatif
    entetes = ["Site", "Commune", "Date", "Milieu", "Cu", "Co", "Zn", "Pb", "As", "Statut"]
    lignes = [entetes]

    for a in analyses:
        concs = {"Cu": a["Cu"], "Co": a["Co"], "Zn": a["Zn"],
                 "Pb": a["Pb"], "As": a["As_val"]}
        resultats = analyser_echantillon(concs, a["type_milieu"])
        resume = resume_contamination(resultats)
        statut = {"CONFORME": "✔", "ATTENTION": "⚠", "CRITIQUE": "✘"}.get(resume["niveau_global"], "?")
        lignes.append([
            a["nom_site"], a["commune"], a["date_prelevement"],
            a["type_milieu"].upper(),
            f"{a['Cu']:.1f}", f"{a['Co']:.1f}", f"{a['Zn']:.1f}",
            f"{a['Pb']:.1f}", f"{a['As_val']:.1f}",
            f"{statut} {resume['niveau_global']}",
        ])

    t = Table(lignes, repeatRows=1)
    t.setStyle(_style_tableau_global())
    contenu.append(t)

    doc.build(contenu)


# ===========================================================================
# UTILITAIRES PDF
# ===========================================================================
def _obtenir_styles() -> dict:
    """Retourne le dictionnaire des styles de paragraphes."""
    base = getSampleStyleSheet()
    return {
        "titre_principal": ParagraphStyle(
            "titre_principal", parent=base["Title"],
            fontSize=16, textColor=colors.HexColor("#2c3e50"),
            spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold"),
        "sous_titre": ParagraphStyle(
            "sous_titre", parent=base["Normal"],
            fontSize=10, textColor=colors.HexColor("#7f8c8d"),
            spaceAfter=4, alignment=TA_CENTER),
        "section": ParagraphStyle(
            "section", parent=base["Heading2"],
            fontSize=11, textColor=colors.white,
            backColor=colors.HexColor("#2c3e50"),
            borderPad=4, spaceBefore=12, spaceAfter=6,
            fontName="Helvetica-Bold", leftIndent=4),
        "corps": ParagraphStyle(
            "corps", parent=base["Normal"],
            fontSize=9, leading=14, alignment=TA_JUSTIFY),
        "pied_page": ParagraphStyle(
            "pied_page", parent=base["Normal"],
            fontSize=7, textColor=colors.grey,
            alignment=TA_CENTER, spaceBefore=4),
    }


def _tableau_info(data: list, styles: dict):
    """Crée un tableau de deux colonnes pour les informations générales."""
    t = Table(data, colWidths=[5*cm, 11*cm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#ecf0f1"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bdc3c7")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _style_tableau_resultats(lignes: list, resultats: dict):
    """Génère le style du tableau de résultats avec coloration selon IP."""
    COULEUR_EN_TETE = colors.HexColor("#2c3e50")
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COULEUR_EN_TETE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bdc3c7")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])

    # Coloration ligne par ligne selon IP
    for i, metal in enumerate(LISTE_METAUX, start=1):
        if metal not in resultats or i >= len(lignes):
            continue
        ip = resultats[metal]["ip"]
        if ip >= 2.0:
            bg = colors.HexColor("#fadbd8")
        elif ip >= 1.0:
            bg = colors.HexColor("#fef9e7")
        else:
            bg = colors.HexColor("#d5f5e3")
        style.add("BACKGROUND", (0, i), (-1, i), bg)

    return style


def _style_tableau_global():
    """Style de base pour le tableau récapitulatif global."""
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bdc3c7")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8f9fa"), colors.white]),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


def _generer_recommandations(resume: dict, resultats: dict, type_milieu: str) -> list:
    """
    Génère des recommandations textuelles automatiques selon les résultats.

    Args:
        resume      : résumé retourné par resume_contamination()
        resultats   : détails par métal
        type_milieu : "sol" ou "eau"

    Returns:
        list : liste de phrases de recommandation
    """
    recs = []

    if resume["niveau_global"] == "CONFORME":
        recs.append("Les concentrations mesurées sont conformes aux normes OMS. "
                    "Continuer la surveillance périodique (recommandée annuellement).")
    else:
        recs.append("Des dépassements des normes environnementales ont été détectés. "
                    "Une investigation approfondie est recommandée.")

    # Recommandations spécifiques par métal
    metaux_critiques = [m for m in LISTE_METAUX
                        if m in resultats and resultats[m]["ip"] >= 2.0]
    if metaux_critiques:
        liste = ", ".join(NOMS_METAUX[m] for m in metaux_critiques)
        recs.append(f"Métaux en dépassement critique : {liste}. "
                    f"Identifier les sources de pollution et mettre en place des mesures correctives.")

    if "Pb" in metaux_critiques:
        recs.append("Le plomb (Pb) est particulièrement dangereux pour la santé humaine. "
                    "Interdire la consommation d'eau ou de cultures issues de ce site jusqu'à assainissement.")

    if "As" in metaux_critiques:
        recs.append("L'arsenic (As) est cancérigène. Une étude de risque sanitaire est obligatoire.")

    if type_milieu == "eau" and resume["niveau_global"] != "CONFORME":
        recs.append("L'eau prélevée ne respecte pas les normes de potabilité OMS. "
                    "Ne pas consommer sans traitement préalable.")

    if type_milieu == "sol":
        recs.append("Éviter les cultures maraîchères sur ce site sans analyse complémentaire "
                    "de la chaîne de transfert sol-plante.")

    recs.append("Ce rapport doit être transmis aux autorités environnementales locales "
                "conformément à la réglementation en vigueur en RDC.")
    return recs
