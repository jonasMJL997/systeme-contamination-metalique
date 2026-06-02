"""
=============================================================================
MODULE : FORMULAIRE D'ENREGISTREMENT DES ÉCHANTILLONS
=============================================================================
Ce module fournit la fenêtre de saisie des données d'analyse terrain.

L'utilisateur peut encoder :
    - Le site de prélèvement (sélection dans la liste ou création)
    - La date du prélèvement
    - Le type de milieu (sol ou eau)
    - Les concentrations mesurées pour chaque métal (Cu, Co, Zn, Pb, As)
    - Des informations complémentaires (profondeur, observateur, remarques)

Les valeurs sont validées avant enregistrement :
    - Toutes les concentrations doivent être numériques et positives
    - La date doit être au format YYYY-MM-DD
    - Un site doit être sélectionné
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date


class FormulaireAnalyse(tk.Toplevel):
    """
    Fenêtre modale pour l'enregistrement d'une nouvelle analyse.
    Hérite de Toplevel pour s'afficher au-dessus de la fenêtre principale.
    """

    def __init__(self, parent, db, callback_actualisation, analyse_existante=None):
        """
        Initialise le formulaire.

        Args:
            parent               : fenêtre parente (MainWindow)
            db                   : instance Database
            callback_actualisation : fonction appelée après sauvegarde pour
                                     rafraîchir la liste des analyses
            analyse_existante    : dict avec les données d'une analyse à modifier
                                   (None = nouveau formulaire vide)
        """
        super().__init__(parent)
        self.db = db
        self.callback = callback_actualisation
        self.analyse_existante = analyse_existante
        self.mode_edition = analyse_existante is not None

        # Configuration de la fenêtre
        titre = "Modifier l'analyse" if self.mode_edition else "Nouvel enregistrement"
        self.title(titre)
        self.geometry("580x680")
        self.resizable(False, False)
        self.grab_set()  # Rend la fenêtre modale (bloque la fenêtre principale)
        self.configure(bg="#f0f4f8")

        self._construire_interface()
        self._charger_sites()

        # Si modification, pré-remplir les champs
        if self.mode_edition:
            self._preremplir(analyse_existante)

    # -----------------------------------------------------------------------
    # CONSTRUCTION DE L'INTERFACE
    # -----------------------------------------------------------------------
    def _construire_interface(self):
        """Construit tous les widgets du formulaire."""

        # ── Titre du formulaire ──────────────────────────────────────────
        cadre_titre = tk.Frame(self, bg="#2c3e50", pady=12)
        cadre_titre.pack(fill="x")
        titre_texte = "Modifier l'analyse" if self.mode_edition else "Enregistrer une nouvelle analyse"
        tk.Label(cadre_titre, text=titre_texte, font=("Segoe UI", 13, "bold"),
                 fg="white", bg="#2c3e50").pack()

        # ── Zone de défilement ────────────────────────────────────────────
        conteneur = tk.Frame(self, bg="#f0f4f8")
        conteneur.pack(fill="both", expand=True, padx=20, pady=10)

        # ── Section : Localisation ────────────────────────────────────────
        self._section(conteneur, "Localisation et date")

        ligne1 = tk.Frame(conteneur, bg="#f0f4f8")
        ligne1.pack(fill="x", pady=3)
        tk.Label(ligne1, text="Site *", width=18, anchor="w",
                 bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
        self.var_site = tk.StringVar()
        self.combo_site = ttk.Combobox(ligne1, textvariable=self.var_site,
                                        width=30, state="readonly")
        self.combo_site.pack(side="left", padx=5)
        tk.Button(ligne1, text="+ Site", command=self._nouveau_site,
                  bg="#3498db", fg="white", relief="flat",
                  font=("Segoe UI", 8), padx=6).pack(side="left")

        self._champ(conteneur, "Date prélèvement *", "var_date",
                    valeur_defaut=str(date.today()))
        tk.Label(conteneur, text="   Format : AAAA-MM-JJ (ex: 2024-03-15)",
                 font=("Segoe UI", 8, "italic"), fg="#7f8c8d",
                 bg="#f0f4f8").pack(anchor="w", padx=26)

        # ── Section : Type de milieu ──────────────────────────────────────
        self._section(conteneur, "Type de milieu")

        ligne_type = tk.Frame(conteneur, bg="#f0f4f8")
        ligne_type.pack(fill="x", pady=3)
        tk.Label(ligne_type, text="Milieu *", width=18, anchor="w",
                 bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
        self.var_milieu = tk.StringVar(value="sol")
        rb_sol = tk.Radiobutton(ligne_type, text="Sol", variable=self.var_milieu,
                                value="sol", bg="#f0f4f8",
                                command=self._adapter_champs_milieu)
        rb_sol.pack(side="left", padx=5)
        rb_eau = tk.Radiobutton(ligne_type, text="Eau", variable=self.var_milieu,
                                value="eau", bg="#f0f4f8",
                                command=self._adapter_champs_milieu)
        rb_eau.pack(side="left")

        # Champs spécifiques (sol ou eau – alternés selon sélection)
        self.cadre_sol = tk.Frame(conteneur, bg="#f0f4f8")
        self.cadre_sol.pack(fill="x")
        self._champ(self.cadre_sol, "Profondeur (cm)", "var_profondeur")

        self.cadre_eau = tk.Frame(conteneur, bg="#f0f4f8")
        self.cadre_eau.pack(fill="x")
        self._champ(self.cadre_eau, "Type d'eau", "var_type_eau",
                    valeur_defaut="rivière")
        self.cadre_eau.pack_forget()  # Masqué par défaut (mode sol)

        # ── Section : Concentrations des métaux ───────────────────────────
        self._section(conteneur, "Concentrations des métaux (mg/kg pour sol · µg/L pour eau)")

        metaux = [
            ("Cuivre (Cu)",   "var_cu",  "Norme sol: 100 mg/kg"),
            ("Cobalt (Co)",   "var_co",  "Norme sol:  40 mg/kg"),
            ("Zinc (Zn)",     "var_zn",  "Norme sol: 200 mg/kg"),
            ("Plomb (Pb)",    "var_pb",  "Norme sol:  50 mg/kg"),
            ("Arsenic (As)",  "var_as",  "Norme sol:  20 mg/kg"),
        ]
        for label, varname, hint in metaux:
            self._champ(conteneur, f"{label} *", varname, hint=hint)

        # ── Section : Informations complémentaires ────────────────────────
        self._section(conteneur, "Informations complémentaires")

        self._champ(conteneur, "Observateur", "var_observateur")

        ligne_rem = tk.Frame(conteneur, bg="#f0f4f8")
        ligne_rem.pack(fill="x", pady=3)
        tk.Label(ligne_rem, text="Remarques", width=18, anchor="w",
                 bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
        self.var_remarques = tk.StringVar()
        tk.Entry(ligne_rem, textvariable=self.var_remarques,
                 width=38, font=("Segoe UI", 9)).pack(side="left", padx=5)

        # ── Boutons d'action ──────────────────────────────────────────────
        cadre_boutons = tk.Frame(self, bg="#f0f4f8")
        cadre_boutons.pack(fill="x", padx=20, pady=10)

        tk.Button(cadre_boutons, text="Annuler", command=self.destroy,
                  bg="#95a5a6", fg="white", relief="flat",
                  font=("Segoe UI", 10), padx=20, pady=6).pack(side="right", padx=5)

        label_btn = "Enregistrer les modifications" if self.mode_edition else "Enregistrer l'analyse"
        tk.Button(cadre_boutons, text=label_btn, command=self._enregistrer,
                  bg="#27ae60", fg="white", relief="flat",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=6).pack(side="right")

    def _section(self, parent, titre: str):
        """Ajoute un séparateur de section avec un titre."""
        cadre = tk.Frame(parent, bg="#dfe6e9", pady=4)
        cadre.pack(fill="x", pady=(10, 4))
        tk.Label(cadre, text=titre, font=("Segoe UI", 9, "bold"),
                 fg="#2c3e50", bg="#dfe6e9", padx=8).pack(anchor="w")

    def _champ(self, parent, label: str, varname: str,
               valeur_defaut: str = "", hint: str = ""):
        """Crée une ligne de formulaire avec étiquette et champ de saisie."""
        ligne = tk.Frame(parent, bg="#f0f4f8")
        ligne.pack(fill="x", pady=2)
        tk.Label(ligne, text=label, width=18, anchor="w",
                 bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
        var = tk.StringVar(value=valeur_defaut)
        setattr(self, varname, var)
        entry = tk.Entry(ligne, textvariable=var, width=28,
                         font=("Segoe UI", 9))
        entry.pack(side="left", padx=5)
        if hint:
            tk.Label(ligne, text=hint, font=("Segoe UI", 8, "italic"),
                     fg="#95a5a6", bg="#f0f4f8").pack(side="left", padx=4)

    # -----------------------------------------------------------------------
    # LOGIQUE MÉTIER
    # -----------------------------------------------------------------------
    def _charger_sites(self):
        """Charge la liste des sites dans la combobox."""
        sites = self.db.obtenir_tous_les_sites()
        self.sites_dict = {f"{s['nom_site']} ({s['commune']})": s['id'] for s in sites}
        self.combo_site["values"] = list(self.sites_dict.keys())
        if self.combo_site["values"]:
            self.combo_site.current(0)

    def _adapter_champs_milieu(self):
        """Affiche/masque les champs spécifiques selon le milieu sélectionné."""
        if self.var_milieu.get() == "sol":
            self.cadre_sol.pack(fill="x")
            self.cadre_eau.pack_forget()
        else:
            self.cadre_sol.pack_forget()
            self.cadre_eau.pack(fill="x")

    def _nouveau_site(self):
        """Ouvre une mini-fenêtre pour créer un site rapidement."""
        fenetre = tk.Toplevel(self)
        fenetre.title("Nouveau site")
        fenetre.geometry("380x280")
        fenetre.grab_set()
        fenetre.configure(bg="#f0f4f8")

        champs = {}
        for label, key in [("Nom du site *", "nom"), ("Commune *", "commune"),
                            ("Latitude GPS", "lat"), ("Longitude GPS", "lon"),
                            ("Description", "desc")]:
            f = tk.Frame(fenetre, bg="#f0f4f8")
            f.pack(fill="x", padx=15, pady=4)
            tk.Label(f, text=label, width=16, anchor="w",
                     bg="#f0f4f8", font=("Segoe UI", 9)).pack(side="left")
            var = tk.StringVar()
            tk.Entry(f, textvariable=var, width=22,
                     font=("Segoe UI", 9)).pack(side="left")
            champs[key] = var

        def sauvegarder_site():
            nom = champs["nom"].get().strip()
            commune = champs["commune"].get().strip()
            if not nom or not commune:
                messagebox.showwarning("Champs requis",
                                       "Le nom du site et la commune sont obligatoires.",
                                       parent=fenetre)
                return
            try:
                lat = float(champs["lat"].get()) if champs["lat"].get() else None
                lon = float(champs["lon"].get()) if champs["lon"].get() else None
            except ValueError:
                messagebox.showwarning("Erreur", "Latitude/longitude doivent être des nombres.",
                                       parent=fenetre)
                return
            self.db.ajouter_site(nom, commune, lat, lon, champs["desc"].get())
            self._charger_sites()
            # Sélectionner automatiquement le nouveau site
            cle = f"{nom} ({commune})"
            if cle in self.sites_dict:
                self.var_site.set(cle)
            fenetre.destroy()

        tk.Button(fenetre, text="Créer le site", command=sauvegarder_site,
                  bg="#27ae60", fg="white", relief="flat",
                  font=("Segoe UI", 10, "bold"), padx=15, pady=5).pack(pady=12)

    def _preremplir(self, analyse):
        """Pré-remplit le formulaire avec les données d'une analyse existante."""
        # Sélection du site
        cle_site = f"{analyse['nom_site']} ({analyse['commune']})"
        if cle_site in self.sites_dict:
            self.var_site.set(cle_site)
        self.var_date.set(analyse["date_prelevement"])
        self.var_milieu.set(analyse["type_milieu"])
        self._adapter_champs_milieu()
        if analyse["profondeur_sol"]:
            self.var_profondeur.set(str(analyse["profondeur_sol"]))
        if analyse["type_eau"]:
            self.var_type_eau.set(str(analyse["type_eau"]))
        self.var_cu.set(str(analyse["Cu"]))
        self.var_co.set(str(analyse["Co"]))
        self.var_zn.set(str(analyse["Zn"]))
        self.var_pb.set(str(analyse["Pb"]))
        self.var_as.set(str(analyse["As_val"]))
        self.var_observateur.set(analyse["observateur"] or "")
        self.var_remarques.set(analyse["remarques"] or "")

    def _enregistrer(self):
        """Valide et sauvegarde l'analyse dans la base de données."""

        # Validation du site
        site_label = self.var_site.get()
        if not site_label or site_label not in self.sites_dict:
            messagebox.showerror("Champ requis", "Veuillez sélectionner un site.")
            return
        site_id = self.sites_dict[site_label]

        # Validation de la date
        date_str = self.var_date.get().strip()
        if not date_str:
            messagebox.showerror("Champ requis", "Veuillez entrer une date de prélèvement.")
            return

        # Validation et conversion des concentrations
        try:
            cu = float(self.var_cu.get())
            co = float(self.var_co.get())
            zn = float(self.var_zn.get())
            pb = float(self.var_pb.get())
            as_val = float(self.var_as.get())
        except ValueError:
            messagebox.showerror("Erreur de saisie",
                                 "Les concentrations doivent être des nombres décimaux.\n"
                                 "Utilisez le point (.) comme séparateur décimal.")
            return

        if any(v < 0 for v in [cu, co, zn, pb, as_val]):
            messagebox.showerror("Valeur invalide", "Les concentrations ne peuvent pas être négatives.")
            return

        # Champs optionnels
        profondeur = None
        if self.var_profondeur.get().strip():
            try:
                profondeur = float(self.var_profondeur.get())
            except ValueError:
                pass

        type_eau = self.var_type_eau.get().strip() if self.var_milieu.get() == "eau" else None

        # Enregistrement en base
        if self.mode_edition:
            # Suppression de l'ancienne analyse, puis recréation
            self.db.supprimer_analyse(self.analyse_existante["id"])

        self.db.ajouter_analyse(
            site_id=site_id,
            date_prelevement=date_str,
            type_milieu=self.var_milieu.get(),
            Cu=cu, Co=co, Zn=zn, Pb=pb, As=as_val,
            profondeur_sol=profondeur,
            type_eau=type_eau,
            observateur=self.var_observateur.get().strip(),
            remarques=self.var_remarques.get().strip()
        )

        action = "modifiée" if self.mode_edition else "enregistrée"
        messagebox.showinfo("Succès", f"L'analyse a été {action} avec succès.")
        self.callback()  # Rafraîchissement de la liste principale
        self.destroy()
