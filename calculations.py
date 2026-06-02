"""
=============================================================================
MODULE DE CALCULS SCIENTIFIQUES
=============================================================================
Ce module implémente les formules mathématiques utilisées en géochimie
environnementale pour évaluer le degré de contamination métallique.

Formules implémentées :
    1. Indice de Pollution (IP)        – Hakanson, 1980
    2. Facteur de Contamination (FC)   – Hakanson, 1980
    3. Indice de Géoaccumulation       – Muller, 1969
    4. Évaluation du risque global

Référence :
    Hakanson, L. (1980). An ecological risk index for aquatic pollution
    control. Water Research, 14(8), 975-1001.

    Muller, G. (1969). Index of geoaccumulation in sediments of the Rhine
    River. Geojournal, 2(3), 108-118.
=============================================================================
"""

import math
from norms import (
    NORMES_SOL, NORMES_EAU, FOND_GEOCHIMIQUE,
    CLASSIFICATION_IGEO, LISTE_METAUX
)


# ===========================================================================
# 1. INDICE DE POLLUTION (IP)
# ===========================================================================
def calculer_indice_pollution(concentration: float, norme: float) -> float:
    """
    Calcule l'Indice de Pollution (IP) d'un métal.

    Formule : IP = Ci / Ni
        où Ci = concentration mesurée
           Ni = norme admissible (OMS ou RDC)

    Interprétation :
        IP < 1  → concentration dans les limites normales
        IP ≥ 1  → dépassement de la norme (pollution détectée)

    Args:
        concentration : valeur mesurée (mg/kg pour sol, µg/L pour eau)
        norme         : valeur limite réglementaire correspondante

    Returns:
        float : indice de pollution (sans unité)
    """
    if norme <= 0:
        return 0.0
    return round(concentration / norme, 3)


# ===========================================================================
# 2. FACTEUR DE CONTAMINATION (FC)
# ===========================================================================
def calculer_facteur_contamination(concentration: float, fond: float) -> float:
    """
    Calcule le Facteur de Contamination (FC) d'un métal dans le sol.

    Formule : FC = C_métal / C_fond
        où C_métal = concentration mesurée dans l'échantillon
           C_fond  = valeur de fond géochimique de la région

    Interprétation (Hakanson, 1980) :
        FC < 1    → pollution très faible
        1 ≤ FC < 3 → pollution faible
        3 ≤ FC < 6 → pollution modérée
        FC ≥ 6    → pollution considérable

    Args:
        concentration : concentration mesurée (mg/kg)
        fond          : valeur de fond géochimique (mg/kg)

    Returns:
        float : facteur de contamination (sans unité)
    """
    if fond <= 0:
        return 0.0
    return round(concentration / fond, 3)


# ===========================================================================
# 3. INDICE DE GÉOACCUMULATION (Igéo)
# ===========================================================================
def calculer_igeo(concentration: float, fond: float) -> float:
    """
    Calcule l'Indice de Géoaccumulation (Igéo) selon Muller (1969).

    Formule : Igéo = log2(Cn / (1.5 × Bn))
        où Cn  = concentration mesurée dans l'échantillon
           Bn  = valeur de fond géochimique
           1.5 = facteur correctif pour les variations lithologiques naturelles

    Classes de Muller (1969) :
        Igéo ≤ 0     → Classe 0 : pratiquement non pollué
        0 < Igéo ≤ 1 → Classe 1 : non pollué à modérément pollué
        1 < Igéo ≤ 2 → Classe 2 : modérément pollué
        2 < Igéo ≤ 3 → Classe 3 : modérément à fortement pollué
        3 < Igéo ≤ 4 → Classe 4 : fortement pollué
        4 < Igéo ≤ 5 → Classe 5 : fortement à très fortement pollué
        Igéo > 5     → Classe 6 : extrêmement pollué

    Args:
        concentration : concentration mesurée (mg/kg)
        fond          : valeur de fond géochimique (mg/kg)

    Returns:
        float : indice de géoaccumulation
    """
    if fond <= 0 or concentration <= 0:
        return 0.0
    valeur = concentration / (1.5 * fond)
    if valeur <= 0:
        return 0.0
    return round(math.log2(valeur), 3)


# ===========================================================================
# 4. CLASSIFICATION DE L'IGÉO
# ===========================================================================
def classer_igeo(igeo: float) -> str:
    """
    Retourne la classification textuelle de l'Indice de Géoaccumulation.

    Args:
        igeo : valeur de l'Igéo calculé

    Returns:
        str : description du niveau de pollution géologique
    """
    for seuil, description in CLASSIFICATION_IGEO:
        if igeo <= seuil:
            return description
    return "Extrêmement pollué"


# ===========================================================================
# 5. ÉVALUATION DU NIVEAU D'ALERTE
# ===========================================================================
def evaluer_alerte(ip: float) -> tuple[str, str]:
    """
    Détermine le niveau d'alerte selon l'Indice de Pollution.

    Niveaux :
        IP < 1    → VERT   : concentration normale (dans les normes)
        1 ≤ IP < 2 → ORANGE : pollution modérée (dépassement léger)
        IP ≥ 2    → ROUGE  : pollution élevée (dépassement important)

    Args:
        ip : indice de pollution

    Returns:
        tuple(couleur_hex, description)
    """
    if ip < 1.0:
        return ("#27ae60", "Normal – Dans les normes")
    elif ip < 2.0:
        return ("#f39c12", "Attention – Pollution modérée")
    else:
        return ("#e74c3c", "Danger – Pollution élevée")


# ===========================================================================
# 6. ANALYSE COMPLÈTE D'UN ÉCHANTILLON
# ===========================================================================
def analyser_echantillon(concentrations: dict, type_milieu: str = "sol") -> dict:
    """
    Effectue l'analyse complète d'un échantillon en calculant tous les indices
    pour chaque métal.

    Args:
        concentrations : dictionnaire {métal: valeur_mesurée}
                         Ex : {"Cu": 230, "Co": 45, "Zn": 120, "Pb": 80, "As": 15}
        type_milieu    : "sol" ou "eau"

    Returns:
        dict : résultats complets avec tous les indices calculés
               Structure :
               {
                 "Cu": {
                   "concentration": 230,
                   "norme": 100,
                   "ip": 2.3,
                   "fc": 4.6,         # uniquement pour les sols
                   "igeo": 1.62,      # uniquement pour les sols
                   "classe_igeo": "Modérément pollué",
                   "alerte_couleur": "#e74c3c",
                   "alerte_texte": "Danger – Pollution élevée"
                 },
                 ...
               }
    """
    normes = NORMES_SOL if type_milieu == "sol" else NORMES_EAU
    resultats = {}

    for metal in LISTE_METAUX:
        if metal not in concentrations:
            continue

        conc = float(concentrations[metal])
        norme = normes.get(metal, 1.0)
        fond = FOND_GEOCHIMIQUE.get(metal, 1.0)

        ip = calculer_indice_pollution(conc, norme)
        couleur, texte_alerte = evaluer_alerte(ip)

        entree = {
            "concentration": conc,
            "norme": norme,
            "ip": ip,
            "alerte_couleur": couleur,
            "alerte_texte": texte_alerte,
        }

        # Les indices FC et Igéo s'appliquent uniquement aux sols
        if type_milieu == "sol":
            fc = calculer_facteur_contamination(conc, fond)
            igeo = calculer_igeo(conc, fond)
            entree["fc"] = fc
            entree["igeo"] = igeo
            entree["classe_igeo"] = classer_igeo(igeo)

        resultats[metal] = entree

    return resultats


# ===========================================================================
# 7. RÉSUMÉ DE CONTAMINATION GLOBALE
# ===========================================================================
def resume_contamination(resultats_analyse: dict) -> dict:
    """
    Calcule un résumé statistique de la contamination globale d'un site.

    Args:
        resultats_analyse : résultats retournés par analyser_echantillon()

    Returns:
        dict : {
            "nb_metaux_conformes": int,
            "nb_metaux_pollution_moderee": int,
            "nb_metaux_pollution_elevee": int,
            "metal_le_plus_pollue": str,
            "ip_max": float,
            "niveau_global": str  ("Conforme", "Attention", "Critique")
        }
    """
    conformes = 0
    moderee = 0
    elevee = 0
    ip_max = 0.0
    metal_max = ""

    for metal, data in resultats_analyse.items():
        ip = data["ip"]
        if ip > ip_max:
            ip_max = ip
            metal_max = metal
        if ip < 1.0:
            conformes += 1
        elif ip < 2.0:
            moderee += 1
        else:
            elevee += 1

    if elevee > 0:
        niveau_global = "CRITIQUE"
    elif moderee > 0:
        niveau_global = "ATTENTION"
    else:
        niveau_global = "CONFORME"

    return {
        "nb_metaux_conformes": conformes,
        "nb_metaux_pollution_moderee": moderee,
        "nb_metaux_pollution_elevee": elevee,
        "metal_le_plus_pollue": metal_max,
        "ip_max": ip_max,
        "niveau_global": niveau_global,
    }
