"""
=============================================================================
MODULE DES NORMES ENVIRONNEMENTALES
=============================================================================
Ce module centralise toutes les valeurs de référence utilisées pour évaluer
la contamination métallique des sols et des eaux.

Sources :
    - OMS (Organisation Mondiale de la Santé)
    - Directives environnementales de la RDC
    - Valeurs de fond géochimique du Katanga (littérature scientifique)

Métaux étudiés : Cu (Cuivre), Co (Cobalt), Zn (Zinc), Pb (Plomb), As (Arsenic)
=============================================================================
"""

# ---------------------------------------------------------------------------
# NORMES POUR LES SOLS (en mg/kg de matière sèche)
# ---------------------------------------------------------------------------
# Ces seuils indiquent la concentration maximale acceptable dans un sol sain.
# Au-delà, le sol est considéré comme pollué.
NORMES_SOL = {
    "Cu": 100.0,   # Cuivre  – norme OMS / directive européenne
    "Co":  40.0,   # Cobalt  – seuil de référence international
    "Zn": 200.0,   # Zinc    – norme OMS
    "Pb":  50.0,   # Plomb   – norme OMS (très toxique)
    "As":  20.0,   # Arsenic – norme OMS (cancérigène)
}

# ---------------------------------------------------------------------------
# NORMES POUR LES EAUX (en µg/L – microgrammes par litre)
# ---------------------------------------------------------------------------
# Ces valeurs correspondent aux directives de l'OMS pour l'eau potable.
NORMES_EAU = {
    "Cu": 2000.0,  # Cuivre  – OMS 2022 : 2 mg/L = 2000 µg/L
    "Co":   50.0,  # Cobalt  – valeur guide provisoire
    "Zn": 3000.0,  # Zinc    – OMS : 3 mg/L
    "Pb":   10.0,  # Plomb   – OMS 2022 : 10 µg/L (très strict)
    "As":   10.0,  # Arsenic – OMS 2022 : 10 µg/L
}

# ---------------------------------------------------------------------------
# VALEURS DE FOND GÉOCHIMIQUE DU KATANGA (en mg/kg)
# ---------------------------------------------------------------------------
# Ce sont les concentrations naturelles dans les sols non perturbés de la
# région du Katanga / Haut-Katanga (RDC).
# Utilisées pour le calcul du Facteur de Contamination (FC) et de l'Igéo.
FOND_GEOCHIMIQUE = {
    "Cu":  50.0,   # Fond naturel élevé dû aux gisements cuprifères
    "Co":  20.0,   # Fond naturel lié aux formations géologiques
    "Zn":  70.0,   # Fond naturel
    "Pb":  20.0,   # Fond naturel
    "As":   5.0,   # Fond naturel
}

# ---------------------------------------------------------------------------
# UNITÉS D'AFFICHAGE
# ---------------------------------------------------------------------------
UNITES = {
    "sol": "mg/kg",
    "eau": "µg/L",
}

# ---------------------------------------------------------------------------
# CLASSIFICATION DE L'INDICE DE GÉOACCUMULATION (Muller, 1969)
# ---------------------------------------------------------------------------
# L'Igéo permet de classer le niveau de contamination géologique d'un sol.
CLASSIFICATION_IGEO = [
    (0,   "Pratiquement non pollué"),
    (1,   "Non pollué à modérément pollué"),
    (2,   "Modérément pollué"),
    (3,   "Modérément à fortement pollué"),
    (4,   "Fortement pollué"),
    (5,   "Fortement à très fortement pollué"),
    (float("inf"), "Extrêmement pollué"),
]

# ---------------------------------------------------------------------------
# NOMS COMPLETS DES MÉTAUX (pour l'affichage et les rapports)
# ---------------------------------------------------------------------------
NOMS_METAUX = {
    "Cu": "Cuivre (Cu)",
    "Co": "Cobalt (Co)",
    "Zn": "Zinc (Zn)",
    "Pb": "Plomb (Pb)",
    "As": "Arsenic (As)",
}

LISTE_METAUX = ["Cu", "Co", "Zn", "Pb", "As"]
