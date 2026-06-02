"""
=============================================================================
MODULE : VISUALISATION GRAPHIQUE
=============================================================================
Ce module génère les graphiques de visualisation des concentrations et des
indices de pollution à l'aide de la bibliothèque Matplotlib.

Graphiques disponibles :
    1. Barres : concentrations vs normes (pour chaque métal)
    2. Indices de pollution (IP) avec ligne de seuil
    3. Facteurs de contamination (FC) – sols uniquement
    4. Indices de géoaccumulation (Igéo) – sols uniquement
    5. Comparaison multi-sites

Chaque graphique est intégré dans une fenêtre Tkinter via FigureCanvasTkAgg.
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from norms import LISTE_METAUX, NOMS_METAUX, NORMES_SOL, NORMES_EAU

try:
    import matplotlib
    matplotlib.use("TkAgg")  # Moteur de rendu compatible Tkinter
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    from matplotlib.figure import Figure
    MATPLOTLIB_DISPONIBLE = True
except ImportError:
    MATPLOTLIB_DISPONIBLE = False


class FenetreGraphiques(tk.Toplevel):
    """
    Fenêtre de visualisation graphique pour une analyse donnée.
    Affiche plusieurs onglets avec différents types de graphiques.
    """

    def __init__(self, parent, analyse: dict, resultats: dict):
        """
        Args:
            parent   : fenêtre parente
            analyse  : données brutes de l'analyse (dict depuis la DB)
            resultats: indices calculés par analyser_echantillon()
        """
        super().__init__(parent)
        self.analyse = analyse
        self.resultats = resultats
        self.type_milieu = analyse["type_milieu"]

        self.title(f"Graphiques – {analyse['nom_site']} ({analyse['date_prelevement']})")
        self.geometry("900x600")
        self.configure(bg="#f0f4f8")

        if not MATPLOTLIB_DISPONIBLE:
            tk.Label(self, text="Matplotlib non installé.\nExécutez : pip install matplotlib",
                     font=("Segoe UI", 12), fg="#e74c3c", bg="#f0f4f8").pack(expand=True)
            return

        self._construire_interface()

    def _construire_interface(self):
        """Crée le notebook d'onglets contenant les différents graphiques."""

        # En-tête
        titre_txt = (f"Site : {self.analyse['nom_site']} | "
                     f"Commune : {self.analyse['commune']} | "
                     f"Date : {self.analyse['date_prelevement']} | "
                     f"Milieu : {self.type_milieu.upper()}")
        tk.Label(self, text=titre_txt, font=("Segoe UI", 9, "bold"),
                 fg="#2c3e50", bg="#ecf0f1", pady=6).pack(fill="x")

        # Notebook d'onglets
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=5, pady=5)

        # Onglet 1 : Concentrations vs normes
        onglet1 = tk.Frame(notebook, bg="white")
        notebook.add(onglet1, text="  Concentrations vs Normes  ")
        self._graphique_concentrations(onglet1)

        # Onglet 2 : Indices de pollution
        onglet2 = tk.Frame(notebook, bg="white")
        notebook.add(onglet2, text="  Indices de Pollution (IP)  ")
        self._graphique_ip(onglet2)

        # Onglets sols uniquement
        if self.type_milieu == "sol":
            onglet3 = tk.Frame(notebook, bg="white")
            notebook.add(onglet3, text="  Facteur de Contamination (FC)  ")
            self._graphique_fc(onglet3)

            onglet4 = tk.Frame(notebook, bg="white")
            notebook.add(onglet4, text="  Indice de Géoaccumulation (Igéo)  ")
            self._graphique_igeo(onglet4)

    # -----------------------------------------------------------------------
    # GRAPHIQUE 1 : CONCENTRATIONS VS NORMES
    # -----------------------------------------------------------------------
    def _graphique_concentrations(self, parent):
        """
        Graphique en barres doubles :
            - Barres bleues = concentrations mesurées
            - Barres rouges = valeurs limites (normes)
        """
        fig = Figure(figsize=(8, 4.5), dpi=95)
        ax = fig.add_subplot(111)

        metaux = [m for m in LISTE_METAUX if m in self.resultats]
        noms = [NOMS_METAUX[m] for m in metaux]
        concentrations = [self.resultats[m]["concentration"] for m in metaux]
        normes = [self.resultats[m]["norme"] for m in metaux]

        x = range(len(metaux))
        largeur = 0.35

        barres_conc = ax.bar([i - largeur/2 for i in x], concentrations,
                              largeur, label="Concentration mesurée",
                              color="#3498db", edgecolor="white", linewidth=0.5)
        barres_norme = ax.bar([i + largeur/2 for i in x], normes,
                               largeur, label="Norme (OMS)",
                               color="#e74c3c", edgecolor="white", linewidth=0.5, alpha=0.8)

        # Valeurs sur les barres
        for barre in barres_conc:
            h = barre.get_height()
            ax.text(barre.get_x() + barre.get_width()/2., h + 0.5,
                    f"{h:.1f}", ha="center", va="bottom", fontsize=8)

        unite = "mg/kg" if self.type_milieu == "sol" else "µg/L"
        ax.set_xlabel("Métaux", fontsize=10)
        ax.set_ylabel(f"Concentration ({unite})", fontsize=10)
        ax.set_title("Concentrations mesurées vs Normes OMS", fontsize=11, fontweight="bold")
        ax.set_xticks(list(x))
        ax.set_xticklabels(noms, rotation=15, ha="right", fontsize=9)
        ax.legend(fontsize=9)
        ax.grid(axis="y", alpha=0.4, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()

        self._integrer_figure(parent, fig)

    # -----------------------------------------------------------------------
    # GRAPHIQUE 2 : INDICES DE POLLUTION (IP)
    # -----------------------------------------------------------------------
    def _graphique_ip(self, parent):
        """
        Graphique en barres de l'Indice de Pollution (IP = Ci/Ni).
        Ligne de référence à IP = 1 (seuil de pollution).
        Code couleur : vert < 1, orange 1–2, rouge ≥ 2.
        """
        fig = Figure(figsize=(8, 4.5), dpi=95)
        ax = fig.add_subplot(111)

        metaux = [m for m in LISTE_METAUX if m in self.resultats]
        noms = [NOMS_METAUX[m] for m in metaux]
        ip_vals = [self.resultats[m]["ip"] for m in metaux]

        # Couleur par niveau
        couleurs = []
        for ip in ip_vals:
            if ip < 1.0:
                couleurs.append("#27ae60")    # vert
            elif ip < 2.0:
                couleurs.append("#f39c12")    # orange
            else:
                couleurs.append("#e74c3c")    # rouge

        barres = ax.bar(noms, ip_vals, color=couleurs, edgecolor="white", linewidth=0.5)

        # Valeurs sur les barres
        for barre, val in zip(barres, ip_vals):
            ax.text(barre.get_x() + barre.get_width()/2., barre.get_height() + 0.02,
                    f"{val:.3f}", ha="center", va="bottom", fontsize=9)

        # Ligne seuil IP = 1
        ax.axhline(y=1.0, color="black", linestyle="--", linewidth=1.5,
                   label="Seuil de pollution (IP = 1)")

        ax.set_xlabel("Métaux", fontsize=10)
        ax.set_ylabel("Indice de Pollution (IP = Ci/Ni)", fontsize=10)
        ax.set_title("Indice de Pollution par métal", fontsize=11, fontweight="bold")
        ax.set_xticklabels(noms, rotation=15, ha="right", fontsize=9)
        ax.legend(fontsize=9)
        ax.grid(axis="y", alpha=0.4, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        # Légende des couleurs
        from matplotlib.patches import Patch
        legende_custom = [
            Patch(color="#27ae60", label="Normal (IP < 1)"),
            Patch(color="#f39c12", label="Pollution modérée (1 ≤ IP < 2)"),
            Patch(color="#e74c3c", label="Pollution élevée (IP ≥ 2)"),
        ]
        ax.legend(handles=legende_custom, fontsize=8, loc="upper right")
        fig.tight_layout()

        self._integrer_figure(parent, fig)

    # -----------------------------------------------------------------------
    # GRAPHIQUE 3 : FACTEUR DE CONTAMINATION (FC)
    # -----------------------------------------------------------------------
    def _graphique_fc(self, parent):
        """
        Graphique en barres du Facteur de Contamination (FC = C/C_fond).
        Seuils de Hakanson (1980) : < 1 / 1–3 / 3–6 / ≥ 6.
        """
        fig = Figure(figsize=(8, 4.5), dpi=95)
        ax = fig.add_subplot(111)

        metaux = [m for m in LISTE_METAUX if m in self.resultats and "fc" in self.resultats[m]]
        noms = [NOMS_METAUX[m] for m in metaux]
        fc_vals = [self.resultats[m]["fc"] for m in metaux]

        couleurs = []
        for fc in fc_vals:
            if fc < 1:
                couleurs.append("#27ae60")
            elif fc < 3:
                couleurs.append("#2ecc71")
            elif fc < 6:
                couleurs.append("#f39c12")
            else:
                couleurs.append("#e74c3c")

        barres = ax.bar(noms, fc_vals, color=couleurs, edgecolor="white")
        for barre, val in zip(barres, fc_vals):
            ax.text(barre.get_x() + barre.get_width()/2., barre.get_height() + 0.05,
                    f"{val:.2f}", ha="center", va="bottom", fontsize=9)

        # Lignes de seuil
        for seuil, style in [(1, ":"), (3, "--"), (6, "-")]:
            ax.axhline(y=seuil, color="gray", linestyle=style, linewidth=1,
                       alpha=0.7, label=f"FC = {seuil}")

        ax.set_xlabel("Métaux", fontsize=10)
        ax.set_ylabel("Facteur de Contamination (FC)", fontsize=10)
        ax.set_title("Facteur de Contamination par métal (Hakanson, 1980)",
                     fontsize=11, fontweight="bold")
        ax.set_xticklabels(noms, rotation=15, ha="right", fontsize=9)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.4, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()

        self._integrer_figure(parent, fig)

    # -----------------------------------------------------------------------
    # GRAPHIQUE 4 : INDICE DE GÉOACCUMULATION (Igéo)
    # -----------------------------------------------------------------------
    def _graphique_igeo(self, parent):
        """
        Graphique en barres de l'Indice de Géoaccumulation (Igéo) selon Muller (1969).
        Barres colorées selon la classe de Muller.
        """
        fig = Figure(figsize=(8, 4.5), dpi=95)
        ax = fig.add_subplot(111)

        metaux = [m for m in LISTE_METAUX if m in self.resultats and "igeo" in self.resultats[m]]
        noms = [NOMS_METAUX[m] for m in metaux]
        igeo_vals = [self.resultats[m]["igeo"] for m in metaux]

        couleurs_palette = ["#27ae60", "#2ecc71", "#f1c40f", "#f39c12", "#e67e22", "#e74c3c"]

        couleurs = []
        for igeo in igeo_vals:
            idx = min(int(max(igeo, 0)), 5)
            couleurs.append(couleurs_palette[idx])

        barres = ax.bar(noms, igeo_vals, color=couleurs, edgecolor="white")
        for barre, val in zip(barres, igeo_vals):
            ax.text(barre.get_x() + barre.get_width()/2.,
                    barre.get_height() + 0.05 if val >= 0 else barre.get_height() - 0.2,
                    f"{val:.2f}", ha="center", va="bottom", fontsize=9)

        # Lignes des classes de Muller
        for classe in range(1, 6):
            ax.axhline(y=classe, color="gray", linestyle="--",
                       linewidth=0.8, alpha=0.6)

        ax.axhline(y=0, color="black", linewidth=1)
        ax.set_xlabel("Métaux", fontsize=10)
        ax.set_ylabel("Indice de Géoaccumulation (Igéo)", fontsize=10)
        ax.set_title("Indice de Géoaccumulation – Muller (1969)",
                     fontsize=11, fontweight="bold")
        ax.set_xticklabels(noms, rotation=15, ha="right", fontsize=9)

        # Annotations des classes
        classes_labels = ["Cl.0", "Cl.1", "Cl.2", "Cl.3", "Cl.4", "Cl.5"]
        for i, lbl in enumerate(classes_labels):
            ax.text(len(metaux) - 0.5, i + 0.1, lbl, fontsize=7,
                    color="gray", va="bottom", ha="right")

        ax.grid(axis="y", alpha=0.3, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()

        self._integrer_figure(parent, fig)

    # -----------------------------------------------------------------------
    # UTILITAIRE : INTÉGRATION DE FIGURE DANS TKINTER
    # -----------------------------------------------------------------------
    def _integrer_figure(self, parent: tk.Frame, fig: Figure):
        """
        Intègre une figure Matplotlib dans un Frame Tkinter.
        Ajoute aussi une barre d'outils de navigation (zoom, export image).

        Args:
            parent : frame Tkinter destinataire
            fig    : figure Matplotlib à intégrer
        """
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Barre d'outils matplotlib (zoom, panoramique, sauvegarde)
        barre_outils = NavigationToolbar2Tk(canvas, parent)
        barre_outils.update()
