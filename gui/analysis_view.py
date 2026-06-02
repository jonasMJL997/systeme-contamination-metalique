"""
=============================================================================
MODULE : VUE DES ANALYSES ET RÉSULTATS
=============================================================================
Ce module affiche les analyses enregistrées avec les résultats calculés
et le système d'alerte par code couleur.

Fonctionnalités :
    - Tableau de toutes les analyses (triées par date)
    - Détail d'une analyse avec indices IP, FC, Igéo pour chaque métal
    - Code couleur automatique : Vert / Orange / Rouge
    - Filtrage par site ou par type de milieu
    - Boutons pour modifier ou supprimer une analyse
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from calculations import analyser_echantillon, resume_contamination
from norms import LISTE_METAUX, NOMS_METAUX


class VueAnalyses(tk.Frame):
    """
    Onglet principal d'affichage des analyses et de leurs résultats.
    Hérite de Frame pour s'intégrer dans le notebook d'onglets.
    """

    def __init__(self, parent, db, ouvrir_formulaire_cb, ouvrir_graphiques_cb):
        """
        Args:
            parent                : widget parent (notebook principal)
            db                    : instance Database
            ouvrir_formulaire_cb  : callback pour ouvrir le formulaire d'édition
            ouvrir_graphiques_cb  : callback pour afficher les graphiques d'une analyse
        """
        super().__init__(parent, bg="#f0f4f8")
        self.db = db
        self.ouvrir_formulaire = ouvrir_formulaire_cb
        self.ouvrir_graphiques = ouvrir_graphiques_cb
        self.analyses_affichees = []  # Cache des analyses actuellement visibles

        self._construire_interface()
        self.actualiser()

    # -----------------------------------------------------------------------
    # CONSTRUCTION DE L'INTERFACE
    # -----------------------------------------------------------------------
    def _construire_interface(self):
        """Construit la barre d'outils, le tableau et le panneau de détail."""

        # ── Barre d'outils supérieure ─────────────────────────────────────
        barre = tk.Frame(self, bg="#2c3e50", pady=8)
        barre.pack(fill="x")

        tk.Label(barre, text="Analyses enregistrées", font=("Segoe UI", 12, "bold"),
                 fg="white", bg="#2c3e50").pack(side="left", padx=15)

        # Filtres
        tk.Label(barre, text="Milieu :", fg="#bdc3c7", bg="#2c3e50",
                 font=("Segoe UI", 9)).pack(side="left", padx=(20, 4))
        self.var_filtre_milieu = tk.StringVar(value="tous")
        combo_milieu = ttk.Combobox(barre, textvariable=self.var_filtre_milieu,
                                     values=["tous", "sol", "eau"],
                                     state="readonly", width=8)
        combo_milieu.pack(side="left")
        combo_milieu.bind("<<ComboboxSelected>>", lambda e: self.actualiser())

        tk.Button(barre, text="Actualiser", command=self.actualiser,
                  bg="#3498db", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=10)

        # ── Tableau des analyses ──────────────────────────────────────────
        cadre_tableau = tk.Frame(self, bg="#f0f4f8")
        cadre_tableau.pack(fill="both", expand=True, padx=10, pady=8)

        colonnes = ("id", "site", "commune", "date", "milieu", "Cu", "Co", "Zn", "Pb", "As", "statut")
        self.tableau = ttk.Treeview(cadre_tableau, columns=colonnes,
                                     show="headings", height=14)

        # Configuration des colonnes du tableau
        entetes = {
            "id": ("ID", 35), "site": ("Site", 120), "commune": ("Commune", 100),
            "date": ("Date", 90), "milieu": ("Milieu", 55),
            "Cu": ("Cu", 65), "Co": ("Co", 65), "Zn": ("Zn", 65),
            "Pb": ("Pb", 65), "As": ("As", 65), "statut": ("Statut global", 130),
        }
        for col, (titre, largeur) in entetes.items():
            self.tableau.heading(col, text=titre)
            self.tableau.column(col, width=largeur, anchor="center")

        # Scrollbar verticale
        scroll_v = ttk.Scrollbar(cadre_tableau, orient="vertical",
                                  command=self.tableau.yview)
        self.tableau.configure(yscrollcommand=scroll_v.set)
        self.tableau.pack(side="left", fill="both", expand=True)
        scroll_v.pack(side="right", fill="y")

        # Double-clic pour afficher le détail
        self.tableau.bind("<Double-1>", self._afficher_detail)

        # ── Panneau d'actions ─────────────────────────────────────────────
        barre_actions = tk.Frame(self, bg="#ecf0f1", pady=6)
        barre_actions.pack(fill="x", padx=10)

        tk.Label(barre_actions, text="Double-cliquez sur une ligne pour voir le détail",
                 font=("Segoe UI", 8, "italic"), fg="#7f8c8d",
                 bg="#ecf0f1").pack(side="left", padx=10)

        tk.Button(barre_actions, text="Graphiques",
                  command=self._voir_graphiques,
                  bg="#8e44ad", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=5)

        tk.Button(barre_actions, text="Supprimer",
                  command=self._supprimer_analyse,
                  bg="#e74c3c", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=5)

        tk.Button(barre_actions, text="Modifier",
                  command=self._modifier_analyse,
                  bg="#f39c12", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right", padx=5)

        # ── Panneau de détail (visible après double-clic) ─────────────────
        self.cadre_detail = tk.Frame(self, bg="#ffffff",
                                      relief="groove", bd=1)
        self.cadre_detail.pack(fill="x", padx=10, pady=(0, 10))
        self.label_detail = tk.Label(self.cadre_detail,
                                      text="Sélectionnez une analyse pour voir le détail.",
                                      font=("Segoe UI", 9, "italic"), fg="#7f8c8d",
                                      bg="#ffffff", wraplength=900, justify="left",
                                      padx=10, pady=8)
        self.label_detail.pack()

    # -----------------------------------------------------------------------
    # CHARGEMENT ET AFFICHAGE DES DONNÉES
    # -----------------------------------------------------------------------
    def actualiser(self):
        """Recharge les analyses depuis la base et met à jour le tableau."""
        # Vider le tableau
        for item in self.tableau.get_children():
            self.tableau.delete(item)
        self.analyses_affichees = []

        analyses = self.db.obtenir_toutes_les_analyses()
        filtre = self.var_filtre_milieu.get()

        for a in analyses:
            if filtre != "tous" and a["type_milieu"] != filtre:
                continue

            # Calcul des indices pour déterminer le statut global
            concs = {"Cu": a["Cu"], "Co": a["Co"], "Zn": a["Zn"],
                     "Pb": a["Pb"], "As": a["As_val"]}
            resultats = analyser_echantillon(concs, a["type_milieu"])
            resume = resume_contamination(resultats)

            # Code couleur selon le statut global
            couleur_tag = {
                "CONFORME": "vert",
                "ATTENTION": "orange",
                "CRITIQUE": "rouge",
            }.get(resume["niveau_global"], "")

            statut_texte = {
                "CONFORME": "✔ Conforme",
                "ATTENTION": "⚠ Attention",
                "CRITIQUE": "✘ Critique",
            }.get(resume["niveau_global"], "")

            ligne = (
                a["id"],
                a["nom_site"],
                a["commune"],
                a["date_prelevement"],
                a["type_milieu"].upper(),
                f"{a['Cu']:.1f}",
                f"{a['Co']:.1f}",
                f"{a['Zn']:.1f}",
                f"{a['Pb']:.1f}",
                f"{a['As_val']:.1f}",
                statut_texte,
            )
            item_id = self.tableau.insert("", "end", values=ligne, tags=(couleur_tag,))
            self.analyses_affichees.append((item_id, dict(a), resultats, resume))

        # Application des couleurs de fond
        self.tableau.tag_configure("vert",   background="#d5f5e3", foreground="#1e8449")
        self.tableau.tag_configure("orange", background="#fef9e7", foreground="#9a6400")
        self.tableau.tag_configure("rouge",  background="#fadbd8", foreground="#922b21")

    def _get_analyse_selectionnee(self):
        """Retourne les données de l'analyse sélectionnée dans le tableau."""
        selection = self.tableau.selection()
        if not selection:
            return None, None, None
        item_id = selection[0]
        for cid, analyse, resultats, resume in self.analyses_affichees:
            if cid == item_id:
                return analyse, resultats, resume
        return None, None, None

    # -----------------------------------------------------------------------
    # ACTIONS UTILISATEUR
    # -----------------------------------------------------------------------
    def _afficher_detail(self, event=None):
        """Affiche le panneau de détail pour l'analyse sélectionnée."""
        analyse, resultats, resume = self._get_analyse_selectionnee()
        if not analyse:
            return

        unite = "mg/kg" if analyse["type_milieu"] == "sol" else "µg/L"
        lignes = [
            f"Site : {analyse['nom_site']} ({analyse['commune']})  |  "
            f"Date : {analyse['date_prelevement']}  |  "
            f"Milieu : {analyse['type_milieu'].upper()}\n"
        ]
        lignes.append(f"{'Métal':<18} {'Conc.':>10} {'Norme':>10} {'IP':>8} {'FC':>8} {'Igéo':>8}   {'Alerte'}")
        lignes.append("─" * 90)

        for metal in LISTE_METAUX:
            if metal not in resultats:
                continue
            d = resultats[metal]
            fc_str = f"{d.get('fc', '—'):>8.3f}" if "fc" in d else "       —"
            igeo_str = f"{d.get('igeo', '—'):>8.3f}" if "igeo" in d else "       —"
            lignes.append(
                f"{NOMS_METAUX[metal]:<18} {d['concentration']:>10.2f} "
                f"{d['norme']:>10.1f} {d['ip']:>8.3f} {fc_str} {igeo_str}   "
                f"{d['alerte_texte']}"
            )

        lignes.append("─" * 90)
        lignes.append(
            f"Statut global : {resume['niveau_global']}  |  "
            f"Métaux conformes : {resume['nb_metaux_conformes']}  |  "
            f"Modérée : {resume['nb_metaux_pollution_moderee']}  |  "
            f"Élevée : {resume['nb_metaux_pollution_elevee']}  |  "
            f"IP max : {resume['ip_max']:.3f} ({resume['metal_le_plus_pollue']})"
        )

        texte = "\n".join(lignes)
        # Mise à jour du panneau de détail
        for widget in self.cadre_detail.winfo_children():
            widget.destroy()
        tk.Label(self.cadre_detail, text=texte,
                 font=("Courier New", 9), fg="#2c3e50", bg="#ffffff",
                 justify="left", padx=10, pady=8).pack(anchor="w")

    def _modifier_analyse(self):
        """Lance le formulaire d'édition pour l'analyse sélectionnée."""
        analyse, _, _ = self._get_analyse_selectionnee()
        if not analyse:
            messagebox.showinfo("Aucune sélection", "Veuillez sélectionner une analyse.")
            return
        self.ouvrir_formulaire(analyse)

    def _supprimer_analyse(self):
        """Demande confirmation puis supprime l'analyse sélectionnée."""
        analyse, _, _ = self._get_analyse_selectionnee()
        if not analyse:
            messagebox.showinfo("Aucune sélection", "Veuillez sélectionner une analyse.")
            return
        confirm = messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer définitivement l'analyse du {analyse['date_prelevement']} "
            f"sur le site {analyse['nom_site']} ?"
        )
        if confirm:
            self.db.supprimer_analyse(analyse["id"])
            self.actualiser()
            self.label_detail.config(text="Analyse supprimée.")

    def _voir_graphiques(self):
        """Ouvre la fenêtre de graphiques pour l'analyse sélectionnée."""
        analyse, resultats, _ = self._get_analyse_selectionnee()
        if not analyse:
            messagebox.showinfo("Aucune sélection", "Veuillez sélectionner une analyse.")
            return
        self.ouvrir_graphiques(analyse, resultats)
