"""
=============================================================================
SYSTÈME INFORMATISÉ DE CONTRÔLE DE LA CONTAMINATION MÉTALLIQUE
DES SOLS ET DES EAUX EN MILIEU MINIER URBAIN
=============================================================================

Titre du mémoire :
    Évaluation de la contamination métallique (Cu, Co, Zn, As, Pb) des sols
    et des eaux autour d'une usine hydrométallurgique à Likasi

Objectif du logiciel :
    Surveiller et évaluer automatiquement la pollution métallique des sols et
    des eaux en milieu urbain minier, notamment à Likasi (Haut-Katanga, RDC).

Fonctionnalités :
    1. Enregistrement des données de terrain (site, date, concentrations)
    2. Calcul automatique des indices de pollution (IP, FC, Igéo)
    3. Comparaison aux normes OMS et directives environnementales de la RDC
    4. Système d'alerte par code couleur (Vert / Orange / Rouge)
    5. Visualisation graphique (barres, indices)
    6. Génération de rapports PDF

Technologies :
    Python 3.x | Tkinter | SQLite | Matplotlib | ReportLab

Usage :
    python main.py

Dépendances à installer (une seule fois) :
    pip install matplotlib reportlab

=============================================================================
"""

import tkinter as tk
from tkinter import messagebox
import sys
import os

# Ajout du répertoire courant au path Python pour les imports relatifs
sys.path.insert(0, os.path.dirname(__file__))


# ===========================================================================
# ÉCRAN D'ACCUEIL (SPLASH SCREEN)
# ===========================================================================
class EcranAccueil(tk.Tk):
    """
    Écran de démarrage affiché pendant 2,5 secondes au lancement.
    Présente le titre du logiciel et les informations institutionnelles.
    """

    def __init__(self):
        super().__init__()

        # Fenêtre sans barre de titre, centrée à l'écran
        self.overrideredirect(True)
        self.configure(bg="#2c3e50")

        largeur, hauteur = 600, 340
        x = (self.winfo_screenwidth() - largeur) // 2
        y = (self.winfo_screenheight() - hauteur) // 2
        self.geometry(f"{largeur}x{hauteur}+{x}+{y}")

        self._construire_contenu()

        # Fermer automatiquement après 2500 ms
        self.after(2500, self._lancer_application)

    def _construire_contenu(self):
        """Construit le contenu de l'écran d'accueil."""
        # Bande colorée supérieure
        bande = tk.Frame(self, bg="#3498db", height=6)
        bande.pack(fill="x")

        # Icône / symbole chimique
        tk.Label(self, text="⚗", font=("Segoe UI", 48),
                 fg="#3498db", bg="#2c3e50").pack(pady=(25, 5))

        # Titre principal
        tk.Label(self,
                 text="CONTRÔLE DE LA CONTAMINATION MÉTALLIQUE",
                 font=("Segoe UI", 13, "bold"), fg="white",
                 bg="#2c3e50").pack()

        # Sous-titre
        tk.Label(self,
                 text="Sols & Eaux  ·  Cu · Co · Zn · Pb · As",
                 font=("Segoe UI", 10), fg="#3498db",
                 bg="#2c3e50").pack(pady=4)

        # Séparateur
        tk.Frame(self, bg="#3498db", height=1).pack(fill="x", padx=40, pady=10)

        # Informations institutionnelles
        tk.Label(self,
                 text="Likasi, Haut-Katanga  |  République Démocratique du Congo",
                 font=("Segoe UI", 9), fg="#bdc3c7", bg="#2c3e50").pack()

        tk.Label(self,
                 text="Mémoire de fin d'études  ·  Évaluation environnementale",
                 font=("Segoe UI", 9), fg="#bdc3c7", bg="#2c3e50").pack(pady=2)

        # Barre de chargement simulée
        tk.Label(self, text="Chargement...", font=("Segoe UI", 8),
                 fg="#7f8c8d", bg="#2c3e50").pack(pady=(15, 5))

        barre_conteneur = tk.Frame(self, bg="#34495e",
                                    width=300, height=6)
        barre_conteneur.pack()
        barre_conteneur.pack_propagate(False)
        self.barre_chargement = tk.Frame(barre_conteneur, bg="#3498db", height=6)
        self.barre_chargement.pack(side="left", fill="y")
        self._animer_barre(0)

        # Bande colorée inférieure
        tk.Frame(self, bg="#3498db", height=4).pack(fill="x", side="bottom")

    def _animer_barre(self, etape: int):
        """Anime la barre de chargement de gauche à droite."""
        if etape <= 300:
            self.barre_chargement.config(width=etape)
            self.after(8, self._animer_barre, etape + 4)

    def _lancer_application(self):
        """Ferme l'écran d'accueil et ouvre la fenêtre principale."""
        self.destroy()
        lancer_application_principale()


# ===========================================================================
# LANCEMENT DE L'APPLICATION PRINCIPALE
# ===========================================================================
def lancer_application_principale():
    """Instancie et lance la fenêtre principale de l'application."""
    try:
        from gui.main_window import FenetrePrincipale
        app = FenetrePrincipale()
        app.mainloop()
    except Exception as e:
        # En cas d'erreur critique, afficher un message et quitter proprement
        racine = tk.Tk()
        racine.withdraw()
        messagebox.showerror(
            "Erreur de démarrage",
            f"Impossible de lancer l'application :\n\n{str(e)}\n\n"
            "Vérifiez que toutes les dépendances sont installées :\n"
            "    pip install matplotlib reportlab"
        )
        racine.destroy()
        sys.exit(1)


def verifier_dependances() -> list:
    """
    Vérifie la disponibilité des bibliothèques optionnelles.

    Returns:
        list : liste des bibliothèques manquantes
    """
    manquantes = []
    for module in ["matplotlib", "reportlab"]:
        try:
            __import__(module)
        except ImportError:
            manquantes.append(module)
    return manquantes


# ===========================================================================
# POINT D'ENTRÉE
# ===========================================================================
if __name__ == "__main__":
    # Avertissement si des bibliothèques optionnelles sont absentes
    manquantes = verifier_dependances()
    if manquantes:
        racine = tk.Tk()
        racine.withdraw()
        liste_pip = " ".join(manquantes)
        reponse = messagebox.askyesno(
            "Bibliothèques optionnelles manquantes",
            f"Les bibliothèques suivantes ne sont pas installées :\n"
            f"  {', '.join(manquantes)}\n\n"
            f"Sans ces bibliothèques :\n"
            f"  - matplotlib : les graphiques ne seront pas disponibles\n"
            f"  - reportlab  : la génération PDF ne sera pas disponible\n\n"
            f"Voulez-vous continuer quand même ?\n\n"
            f"(Pour les installer : pip install {liste_pip})"
        )
        racine.destroy()
        if not reponse:
            sys.exit(0)

    # Lancement de l'écran d'accueil
    splash = EcranAccueil()
    splash.mainloop()
