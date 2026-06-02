"""
=============================================================================
MODULE : FENÊTRE PRINCIPALE DE L'APPLICATION
=============================================================================
Ce module définit la fenêtre principale (MainWindow) de l'application.

La fenêtre est organisée en onglets :
    1. Tableau de bord  – statistiques globales de la base de données
    2. Analyses         – liste et détail des analyses enregistrées
    3. Sites            – gestion des points d'échantillonnage
    4. À propos         – informations sur le logiciel et les normes utilisées

Navigation :
    - Menu Fichier : nouvel enregistrement, rapport PDF, quitter
    - Menu Données : gérer les sites
    - Menu Aide    : à propos
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox

from database import Database
from gui.sample_form import FormulaireAnalyse
from gui.analysis_view import VueAnalyses
from gui.charts_view import FenetreGraphiques
from gui.report_generator import generer_rapport_pdf


class FenetrePrincipale(tk.Tk):
    """
    Fenêtre principale de l'application.
    Point d'entrée unique après le splash screen.
    """

    def __init__(self):
        super().__init__()

        # Connexion à la base de données
        self.db = Database()

        # Configuration de la fenêtre
        self.title("Système de Contrôle de la Contamination Métallique – Likasi, RDC")
        self.geometry("1050x720")
        self.minsize(800, 600)
        self.configure(bg="#f0f4f8")

        # Gestion de la fermeture propre
        self.protocol("WM_DELETE_WINDOW", self._quitter)

        self._construire_menu()
        self._construire_en_tete()
        self._construire_notebook()
        self._construire_barre_statut()

        self.actualiser_statut()

    # -----------------------------------------------------------------------
    # CONSTRUCTION DE L'INTERFACE
    # -----------------------------------------------------------------------
    def _construire_menu(self):
        """Crée la barre de menus de l'application."""
        barre_menu = tk.Menu(self)
        self.config(menu=barre_menu)

        # Menu Fichier
        menu_fichier = tk.Menu(barre_menu, tearoff=0)
        barre_menu.add_cascade(label="Fichier", menu=menu_fichier)
        menu_fichier.add_command(label="Nouvel enregistrement\tCtrl+N",
                                  command=self._nouveau_enregistrement)
        menu_fichier.add_separator()
        menu_fichier.add_command(label="Générer rapport PDF global",
                                  command=lambda: generer_rapport_pdf(self, self.db))
        menu_fichier.add_separator()
        menu_fichier.add_command(label="Quitter\tCtrl+Q", command=self._quitter)

        # Menu Données
        menu_donnees = tk.Menu(barre_menu, tearoff=0)
        barre_menu.add_cascade(label="Données", menu=menu_donnees)
        menu_donnees.add_command(label="Gérer les sites",
                                  command=lambda: self.notebook.select(self.onglet_sites) if hasattr(self, 'onglet_sites') else None)
        menu_donnees.add_command(label="Actualiser les analyses",
                                  command=lambda: self.vue_analyses.actualiser())

        # Menu Aide
        menu_aide = tk.Menu(barre_menu, tearoff=0)
        barre_menu.add_cascade(label="Aide", menu=menu_aide)
        menu_aide.add_command(label="À propos du logiciel",
                               command=self._afficher_a_propos)
        menu_aide.add_command(label="Normes environnementales utilisées",
                               command=self._afficher_normes)

        # Raccourcis clavier
        self.bind("<Control-n>", lambda e: self._nouveau_enregistrement())
        self.bind("<Control-q>", lambda e: self._quitter())

    def _construire_en_tete(self):
        """Construit la barre d'en-tête avec titre et boutons rapides."""
        en_tete = tk.Frame(self, bg="#2c3e50", pady=10)
        en_tete.pack(fill="x")

        # Logo textuel et titre
        cadre_titre = tk.Frame(en_tete, bg="#2c3e50")
        cadre_titre.pack(side="left", padx=20)
        tk.Label(cadre_titre, text="⚗",
                 font=("Segoe UI", 22), fg="#3498db", bg="#2c3e50").pack(side="left")
        cadre_texte = tk.Frame(cadre_titre, bg="#2c3e50")
        cadre_texte.pack(side="left", padx=8)
        tk.Label(cadre_texte, text="SYSTÈME DE CONTRÔLE DE LA CONTAMINATION MÉTALLIQUE",
                 font=("Segoe UI", 11, "bold"), fg="white", bg="#2c3e50").pack(anchor="w")
        tk.Label(cadre_texte, text="Cu  ·  Co  ·  Zn  ·  Pb  ·  As  |  Sols & Eaux  |  Likasi, RDC",
                 font=("Segoe UI", 9), fg="#bdc3c7", bg="#2c3e50").pack(anchor="w")

        # Boutons rapides
        cadre_boutons = tk.Frame(en_tete, bg="#2c3e50")
        cadre_boutons.pack(side="right", padx=20)

        tk.Button(cadre_boutons, text="+ Nouvelle analyse",
                  command=self._nouveau_enregistrement,
                  bg="#27ae60", fg="white", relief="flat",
                  font=("Segoe UI", 10, "bold"), padx=15, pady=5).pack(side="left", padx=5)

        tk.Button(cadre_boutons, text="Rapport PDF",
                  command=lambda: generer_rapport_pdf(self, self.db),
                  bg="#8e44ad", fg="white", relief="flat",
                  font=("Segoe UI", 10), padx=12, pady=5).pack(side="left", padx=5)

    def _construire_notebook(self):
        """Crée le notebook d'onglets principal."""
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(5, 0))

        # Onglet 1 : Tableau de bord
        self.onglet_dashboard = tk.Frame(self.notebook, bg="#f0f4f8")
        self.notebook.add(self.onglet_dashboard, text="  Tableau de bord  ")
        self._construire_dashboard(self.onglet_dashboard)

        # Onglet 2 : Analyses
        self.vue_analyses = VueAnalyses(
            self.notebook, self.db,
            ouvrir_formulaire_cb=self._modifier_analyse,
            ouvrir_graphiques_cb=self._ouvrir_graphiques
        )
        self.notebook.add(self.vue_analyses, text="  Analyses  ")

        # Onglet 3 : Sites
        self.onglet_sites = tk.Frame(self.notebook, bg="#f0f4f8")
        self.notebook.add(self.onglet_sites, text="  Sites  ")
        self._construire_onglet_sites(self.onglet_sites)

        # Onglet 4 : À propos
        onglet_apropos = tk.Frame(self.notebook, bg="#f0f4f8")
        self.notebook.add(onglet_apropos, text="  À propos  ")
        self._construire_a_propos(onglet_apropos)

    def _construire_barre_statut(self):
        """Crée la barre de statut en bas de la fenêtre."""
        self.barre_statut = tk.Frame(self, bg="#34495e", pady=3)
        self.barre_statut.pack(fill="x", side="bottom")
        self.label_statut = tk.Label(self.barre_statut,
                                      text="Chargement...",
                                      font=("Segoe UI", 8), fg="#ecf0f1",
                                      bg="#34495e")
        self.label_statut.pack(side="left", padx=10)

    # -----------------------------------------------------------------------
    # TABLEAU DE BORD
    # -----------------------------------------------------------------------
    def _construire_dashboard(self, parent):
        """Construit le tableau de bord avec les statistiques générales."""
        # Titre
        tk.Label(parent, text="Tableau de bord", font=("Segoe UI", 14, "bold"),
                 fg="#2c3e50", bg="#f0f4f8").pack(pady=(20, 5))
        tk.Label(parent,
                 text="Vue d'ensemble de la base de données de contamination",
                 font=("Segoe UI", 10), fg="#7f8c8d", bg="#f0f4f8").pack()

        # Cadre des statistiques
        self.cadre_stats = tk.Frame(parent, bg="#f0f4f8")
        self.cadre_stats.pack(pady=30)

        # Ces labels seront mis à jour par actualiser_statut()
        self.stats_labels = {}
        stats_config = [
            ("nb_sites",          "Sites\nenregistrés",  "#3498db"),
            ("nb_analyses",       "Analyses\ntotales",    "#27ae60"),
            ("nb_analyses_sol",   "Analyses\nde sol",     "#e67e22"),
            ("nb_analyses_eau",   "Analyses\nd'eau",      "#9b59b6"),
        ]
        for key, titre, couleur in stats_config:
            cadre = tk.Frame(self.cadre_stats, bg=couleur,
                              padx=30, pady=20, relief="flat")
            cadre.pack(side="left", padx=15)
            lbl_val = tk.Label(cadre, text="—", font=("Segoe UI", 28, "bold"),
                                fg="white", bg=couleur)
            lbl_val.pack()
            tk.Label(cadre, text=titre, font=("Segoe UI", 9),
                     fg="white", bg=couleur, justify="center").pack()
            self.stats_labels[key] = lbl_val

        # Dernière analyse
        cadre_derniere = tk.Frame(parent, bg="#ecf0f1",
                                   padx=20, pady=15, relief="groove", bd=1)
        cadre_derniere.pack(pady=10)
        tk.Label(cadre_derniere, text="Dernière analyse enregistrée :",
                 font=("Segoe UI", 10, "bold"), fg="#2c3e50",
                 bg="#ecf0f1").pack()
        self.label_derniere = tk.Label(cadre_derniere, text="—",
                                        font=("Segoe UI", 12),
                                        fg="#3498db", bg="#ecf0f1")
        self.label_derniere.pack(pady=5)

        # Bouton d'accès rapide
        tk.Button(parent, text="Voir toutes les analyses →",
                  command=lambda: self.notebook.select(self.vue_analyses),
                  bg="#3498db", fg="white", relief="flat",
                  font=("Segoe UI", 10), padx=20, pady=8).pack(pady=10)

    # -----------------------------------------------------------------------
    # ONGLET GESTION DES SITES
    # -----------------------------------------------------------------------
    def _construire_onglet_sites(self, parent):
        """Construit l'onglet de gestion des sites d'échantillonnage."""
        barre = tk.Frame(parent, bg="#2c3e50", pady=8)
        barre.pack(fill="x")
        tk.Label(barre, text="Gestion des sites d'échantillonnage",
                 font=("Segoe UI", 12, "bold"), fg="white", bg="#2c3e50").pack(side="left", padx=15)
        tk.Button(barre, text="+ Nouveau site", command=self._nouveau_site,
                  bg="#27ae60", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=10)

        # Tableau des sites
        cadre = tk.Frame(parent, bg="#f0f4f8")
        cadre.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("id", "nom_site", "commune", "latitude", "longitude", "description")
        self.tableau_sites = ttk.Treeview(cadre, columns=cols,
                                           show="headings", height=18)
        entetes = [("id", "ID", 35), ("nom_site", "Nom du site", 150),
                   ("commune", "Commune", 120), ("latitude", "Latitude", 90),
                   ("longitude", "Longitude", 90), ("description", "Description", 300)]
        for col, titre, largeur in entetes:
            self.tableau_sites.heading(col, text=titre)
            self.tableau_sites.column(col, width=largeur)
        scroll = ttk.Scrollbar(cadre, orient="vertical",
                                command=self.tableau_sites.yview)
        self.tableau_sites.configure(yscrollcommand=scroll.set)
        self.tableau_sites.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # Boutons d'action sites
        barre_actions = tk.Frame(parent, bg="#ecf0f1", pady=6)
        barre_actions.pack(fill="x", padx=10)
        tk.Button(barre_actions, text="Supprimer le site sélectionné",
                  command=self._supprimer_site,
                  bg="#e74c3c", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=5)
        tk.Label(barre_actions,
                 text="Attention : la suppression d'un site efface aussi toutes ses analyses.",
                 font=("Segoe UI", 8, "italic"), fg="#e74c3c", bg="#ecf0f1").pack(side="left", padx=10)

        self.actualiser_sites()

    def actualiser_sites(self):
        """Recharge la liste des sites dans le tableau."""
        for item in self.tableau_sites.get_children():
            self.tableau_sites.delete(item)
        for s in self.db.obtenir_tous_les_sites():
            self.tableau_sites.insert("", "end", values=(
                s["id"], s["nom_site"], s["commune"],
                s["latitude"] or "—", s["longitude"] or "—",
                s["description"] or ""
            ))

    # -----------------------------------------------------------------------
    # ONGLET À PROPOS
    # -----------------------------------------------------------------------
    def _construire_a_propos(self, parent):
        """Affiche les informations sur le logiciel."""
        cadre = tk.Frame(parent, bg="#f0f4f8")
        cadre.pack(expand=True)

        texte_apropos = """
SYSTÈME INFORMATISÉ DE CONTRÔLE DE LA CONTAMINATION MÉTALLIQUE
DES SOLS ET DES EAUX EN MILIEU MINIER URBAIN

Développé dans le cadre d'un mémoire de fin d'études
Université de Likasi – République Démocratique du Congo

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OBJECTIF
Surveiller et évaluer automatiquement la contamination métallique
(Cu, Co, Zn, Pb, As) des sols et des eaux autour des usines
hydrométallurgiques de la région de Likasi (Haut-Katanga).

FONCTIONNALITÉS
  • Enregistrement des données d'échantillonnage terrain
  • Calcul automatique des indices de pollution (IP, FC, Igéo)
  • Comparaison aux normes OMS et directives RDC
  • Système d'alerte par code couleur (Vert / Orange / Rouge)
  • Visualisation graphique des résultats (Matplotlib)
  • Génération de rapports PDF (ReportLab)

FORMULES SCIENTIFIQUES UTILISÉES
  • IP  = Ci / Ni                (Hakanson, 1980)
  • FC  = C_métal / C_fond       (Hakanson, 1980)
  • Igéo = log₂(Cn / 1.5·Bn)    (Muller, 1969)

TECHNOLOGIES
  Python 3.x  |  Tkinter  |  SQLite  |  Matplotlib  |  ReportLab

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RÉFÉRENCES
  Hakanson, L. (1980). An ecological risk index for aquatic pollution
  control. Water Research, 14(8), 975–1001.

  Muller, G. (1969). Index of geoaccumulation in sediments of the
  Rhine River. Geojournal, 2(3), 108–118.

  OMS (2022). Directives de qualité pour l'eau de boisson. 4e édition.
"""
        tk.Label(cadre, text=texte_apropos, font=("Courier New", 9),
                 fg="#2c3e50", bg="#f0f4f8", justify="left",
                 padx=40, pady=20).pack()

    # -----------------------------------------------------------------------
    # ACTIONS
    # -----------------------------------------------------------------------
    def _nouveau_enregistrement(self):
        """Ouvre le formulaire de saisie d'une nouvelle analyse."""
        FormulaireAnalyse(self, self.db, self._apres_enregistrement)

    def _modifier_analyse(self, analyse: dict):
        """Ouvre le formulaire en mode édition pour une analyse existante."""
        FormulaireAnalyse(self, self.db, self._apres_enregistrement, analyse)

    def _apres_enregistrement(self):
        """Callback appelé après enregistrement ou modification d'une analyse."""
        self.vue_analyses.actualiser()
        self.actualiser_statut()

    def _ouvrir_graphiques(self, analyse: dict, resultats: dict):
        """Ouvre la fenêtre de visualisation graphique."""
        FenetreGraphiques(self, analyse, resultats)

    def _nouveau_site(self):
        """Ouvre le mini-formulaire de création de site."""
        fenetre = tk.Toplevel(self)
        fenetre.title("Nouveau site")
        fenetre.geometry("400x300")
        fenetre.grab_set()
        fenetre.configure(bg="#f0f4f8")

        champs = {}
        for label, key in [("Nom du site *", "nom"), ("Commune *", "commune"),
                            ("Latitude GPS", "lat"), ("Longitude GPS", "lon"),
                            ("Description", "desc")]:
            f = tk.Frame(fenetre, bg="#f0f4f8")
            f.pack(fill="x", padx=20, pady=5)
            tk.Label(f, text=label, width=18, anchor="w",
                     bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
            var = tk.StringVar()
            tk.Entry(f, textvariable=var, width=22,
                     font=("Segoe UI", 9)).pack(side="left")
            champs[key] = var

        def sauvegarder():
            nom = champs["nom"].get().strip()
            commune = champs["commune"].get().strip()
            if not nom or not commune:
                messagebox.showwarning("Champs requis",
                                       "Nom et commune sont obligatoires.", parent=fenetre)
                return
            try:
                lat = float(champs["lat"].get()) if champs["lat"].get() else None
                lon = float(champs["lon"].get()) if champs["lon"].get() else None
            except ValueError:
                messagebox.showwarning("Erreur",
                                       "Latitude/Longitude doivent être des nombres.", parent=fenetre)
                return
            self.db.ajouter_site(nom, commune, lat, lon, champs["desc"].get())
            self.actualiser_sites()
            messagebox.showinfo("Succès", f"Site '{nom}' créé.", parent=fenetre)
            fenetre.destroy()

        tk.Button(fenetre, text="Créer le site", command=sauvegarder,
                  bg="#27ae60", fg="white", relief="flat",
                  font=("Segoe UI", 10, "bold"), padx=15, pady=6).pack(pady=15)

    def _supprimer_site(self):
        """Supprime le site sélectionné dans le tableau des sites."""
        selection = self.tableau_sites.selection()
        if not selection:
            messagebox.showinfo("Aucune sélection", "Sélectionnez un site à supprimer.")
            return
        vals = self.tableau_sites.item(selection[0])["values"]
        site_id, nom_site = vals[0], vals[1]
        if messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer le site '{nom_site}' et TOUTES ses analyses associées ?\n"
            "Cette action est irréversible."
        ):
            self.db.supprimer_site(site_id)
            self.actualiser_sites()
            self.vue_analyses.actualiser()
            self.actualiser_statut()

    # -----------------------------------------------------------------------
    # MISE À JOUR DU STATUT
    # -----------------------------------------------------------------------
    def actualiser_statut(self):
        """Met à jour le tableau de bord et la barre de statut."""
        stats = self.db.obtenir_statistiques()

        # Mise à jour des cartes de statistiques
        for key, lbl in self.stats_labels.items():
            lbl.config(text=str(stats.get(key, "—")))
        self.label_derniere.config(text=stats.get("derniere_analyse", "—"))

        # Mise à jour de la barre de statut
        self.label_statut.config(
            text=f"Base de données : {stats['nb_sites']} sites  |  "
                 f"{stats['nb_analyses']} analyses  "
                 f"({stats['nb_analyses_sol']} sols, {stats['nb_analyses_eau']} eaux)"
        )

    # -----------------------------------------------------------------------
    # FENÊTRES DE DIALOGUE
    # -----------------------------------------------------------------------
    def _afficher_a_propos(self):
        """Sélectionne l'onglet À propos."""
        self.notebook.select(3)

    def _afficher_normes(self):
        """Affiche une fenêtre avec les normes environnementales."""
        from norms import NORMES_SOL, NORMES_EAU, FOND_GEOCHIMIQUE
        fenetre = tk.Toplevel(self)
        fenetre.title("Normes environnementales utilisées")
        fenetre.geometry("500x420")
        fenetre.configure(bg="#f0f4f8")

        texte = (
            "NORMES POUR LES SOLS (mg/kg) – OMS\n"
            + "\n".join(f"  {m} : {v}" for m, v in NORMES_SOL.items())
            + "\n\nNORMES POUR LES EAUX (µg/L) – OMS\n"
            + "\n".join(f"  {m} : {v}" for m, v in NORMES_EAU.items())
            + "\n\nFOND GÉOCHIMIQUE KATANGA (mg/kg)\n"
            + "\n".join(f"  {m} : {v}" for m, v in FOND_GEOCHIMIQUE.items())
        )
        tk.Label(fenetre, text=texte, font=("Courier New", 10),
                 fg="#2c3e50", bg="#f0f4f8", justify="left",
                 padx=30, pady=20).pack()

    def _quitter(self):
        """Ferme proprement l'application."""
        if messagebox.askyesno("Quitter", "Quitter l'application ?"):
            self.db.fermer()
            self.destroy()
