"""
=============================================================================
MODULE DE GESTION DE LA BASE DE DONNÉES
=============================================================================
Ce module gère toutes les opérations sur la base de données SQLite.

La base de données contient deux tables principales :
    1. sites    – Informations sur les points d'échantillonnage
    2. analyses – Concentrations mesurées et résultats calculés

Structure de la base :
    Table SITES :
        id, nom_site, commune, latitude, longitude, description, date_creation

    Table ANALYSES :
        id, site_id, date_prelevement, type_milieu, profondeur_sol,
        type_eau, Cu, Co, Zn, Pb, As, observateur, remarques

Utilisation :
    db = Database()
    db.ajouter_site("Shituru 1", "Shituru", -11.003, 26.732)
    db.ajouter_analyse(site_id=1, date="2024-03-15", type_milieu="sol", ...)
=============================================================================
"""

import sqlite3
import os
from datetime import datetime


# Chemin de la base de données (dossier data/ dans le répertoire du projet)
DOSSIER_DATA = os.path.join(os.path.dirname(__file__), "data")
CHEMIN_BD = os.path.join(DOSSIER_DATA, "contamination.db")


class Database:
    """
    Classe principale de gestion de la base de données SQLite.

    Cette classe fournit toutes les méthodes nécessaires pour :
    - Créer et initialiser la base de données
    - Enregistrer, lire, modifier et supprimer des sites
    - Enregistrer, lire, modifier et supprimer des analyses
    """

    def __init__(self):
        """
        Initialise la connexion à la base de données.
        Crée le dossier data/ et les tables si ils n'existent pas encore.
        """
        # Création du dossier de données si nécessaire
        os.makedirs(DOSSIER_DATA, exist_ok=True)

        # Connexion à la base de données (créée automatiquement si absente)
        self.connexion = sqlite3.connect(CHEMIN_BD)
        self.connexion.row_factory = sqlite3.Row  # Résultats accessibles par nom de colonne
        self.connexion.execute("PRAGMA foreign_keys = ON")  # Activation des clés étrangères

        # Création des tables si elles n'existent pas
        self._creer_tables()

    # -----------------------------------------------------------------------
    # CRÉATION DES TABLES
    # -----------------------------------------------------------------------
    def _creer_tables(self):
        """
        Crée les tables de la base de données si elles n'existent pas.
        Appelée automatiquement à l'initialisation.
        """
        curseur = self.connexion.cursor()

        # Table des sites d'échantillonnage
        curseur.execute("""
            CREATE TABLE IF NOT EXISTS sites (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                nom_site        TEXT    NOT NULL,
                commune         TEXT    NOT NULL,
                latitude        REAL,
                longitude       REAL,
                description     TEXT,
                date_creation   TEXT    DEFAULT (date('now'))
            )
        """)

        # Table des analyses de terrain
        curseur.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                site_id             INTEGER NOT NULL,
                date_prelevement    TEXT    NOT NULL,
                type_milieu         TEXT    NOT NULL CHECK(type_milieu IN ('sol', 'eau')),
                profondeur_sol      REAL,
                type_eau            TEXT,
                Cu                  REAL    DEFAULT 0,
                Co                  REAL    DEFAULT 0,
                Zn                  REAL    DEFAULT 0,
                Pb                  REAL    DEFAULT 0,
                As_val              REAL    DEFAULT 0,
                observateur         TEXT,
                remarques           TEXT,
                date_enregistrement TEXT    DEFAULT (datetime('now')),
                FOREIGN KEY (site_id) REFERENCES sites(id) ON DELETE CASCADE
            )
        """)

        self.connexion.commit()

    # -----------------------------------------------------------------------
    # GESTION DES SITES
    # -----------------------------------------------------------------------
    def ajouter_site(self, nom_site: str, commune: str,
                     latitude: float = None, longitude: float = None,
                     description: str = "") -> int:
        """
        Enregistre un nouveau site d'échantillonnage dans la base.

        Args:
            nom_site    : nom du point de prélèvement (ex: "Shituru 1")
            commune     : commune où se situe le site (ex: "Shituru")
            latitude    : coordonnée GPS latitude (ex: -11.003)
            longitude   : coordonnée GPS longitude (ex: 26.732)
            description : notes complémentaires sur le site

        Returns:
            int : identifiant du site créé
        """
        curseur = self.connexion.cursor()
        curseur.execute("""
            INSERT INTO sites (nom_site, commune, latitude, longitude, description)
            VALUES (?, ?, ?, ?, ?)
        """, (nom_site, commune, latitude, longitude, description))
        self.connexion.commit()
        return curseur.lastrowid

    def obtenir_tous_les_sites(self) -> list:
        """
        Récupère la liste de tous les sites enregistrés.

        Returns:
            list : liste de Row (accessibles par nom de colonne)
        """
        curseur = self.connexion.cursor()
        curseur.execute("SELECT * FROM sites ORDER BY commune, nom_site")
        return curseur.fetchall()

    def obtenir_site_par_id(self, site_id: int):
        """Récupère un site par son identifiant."""
        curseur = self.connexion.cursor()
        curseur.execute("SELECT * FROM sites WHERE id = ?", (site_id,))
        return curseur.fetchone()

    def modifier_site(self, site_id: int, nom_site: str, commune: str,
                      latitude: float = None, longitude: float = None,
                      description: str = ""):
        """Met à jour les informations d'un site existant."""
        curseur = self.connexion.cursor()
        curseur.execute("""
            UPDATE sites
            SET nom_site = ?, commune = ?, latitude = ?, longitude = ?, description = ?
            WHERE id = ?
        """, (nom_site, commune, latitude, longitude, description, site_id))
        self.connexion.commit()

    def supprimer_site(self, site_id: int):
        """
        Supprime un site et toutes ses analyses associées.
        (La suppression en cascade est activée via FOREIGN KEY)
        """
        curseur = self.connexion.cursor()
        curseur.execute("DELETE FROM sites WHERE id = ?", (site_id,))
        self.connexion.commit()

    # -----------------------------------------------------------------------
    # GESTION DES ANALYSES
    # -----------------------------------------------------------------------
    def ajouter_analyse(self, site_id: int, date_prelevement: str,
                        type_milieu: str, Cu: float, Co: float,
                        Zn: float, Pb: float, As: float,
                        profondeur_sol: float = None, type_eau: str = None,
                        observateur: str = "", remarques: str = "") -> int:
        """
        Enregistre une nouvelle analyse dans la base de données.

        Args:
            site_id          : identifiant du site (clé étrangère)
            date_prelevement : date du prélèvement (format YYYY-MM-DD)
            type_milieu      : "sol" ou "eau"
            Cu, Co, Zn, Pb, As : concentrations mesurées
                                  (mg/kg pour sol, µg/L pour eau)
            profondeur_sol   : profondeur de prélèvement en cm (pour les sols)
            type_eau         : type d'eau (ex: "rivière", "souterraine", "robinet")
            observateur      : nom du technicien ou chercheur
            remarques        : observations de terrain

        Returns:
            int : identifiant de l'analyse créée
        """
        curseur = self.connexion.cursor()
        curseur.execute("""
            INSERT INTO analyses
                (site_id, date_prelevement, type_milieu, profondeur_sol,
                 type_eau, Cu, Co, Zn, Pb, As_val,
                 observateur, remarques)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (site_id, date_prelevement, type_milieu, profondeur_sol,
              type_eau, Cu, Co, Zn, Pb, As,
              observateur, remarques))
        self.connexion.commit()
        return curseur.lastrowid

    def obtenir_toutes_les_analyses(self) -> list:
        """
        Récupère toutes les analyses avec le nom du site associé.

        Returns:
            list : analyses triées par date (les plus récentes en premier)
        """
        curseur = self.connexion.cursor()
        curseur.execute("""
            SELECT a.*, s.nom_site, s.commune
            FROM analyses a
            JOIN sites s ON a.site_id = s.id
            ORDER BY a.date_prelevement DESC
        """)
        return curseur.fetchall()

    def obtenir_analyses_par_site(self, site_id: int) -> list:
        """Récupère toutes les analyses d'un site spécifique."""
        curseur = self.connexion.cursor()
        curseur.execute("""
            SELECT a.*, s.nom_site, s.commune
            FROM analyses a
            JOIN sites s ON a.site_id = s.id
            WHERE a.site_id = ?
            ORDER BY a.date_prelevement DESC
        """, (site_id,))
        return curseur.fetchall()

    def obtenir_analyse_par_id(self, analyse_id: int):
        """Récupère une analyse par son identifiant."""
        curseur = self.connexion.cursor()
        curseur.execute("""
            SELECT a.*, s.nom_site, s.commune
            FROM analyses a
            JOIN sites s ON a.site_id = s.id
            WHERE a.id = ?
        """, (analyse_id,))
        return curseur.fetchone()

    def supprimer_analyse(self, analyse_id: int):
        """Supprime une analyse de la base de données."""
        curseur = self.connexion.cursor()
        curseur.execute("DELETE FROM analyses WHERE id = ?", (analyse_id,))
        self.connexion.commit()

    def obtenir_statistiques(self) -> dict:
        """
        Calcule des statistiques globales pour le tableau de bord.

        Returns:
            dict : {
                "nb_sites": int,
                "nb_analyses": int,
                "nb_analyses_sol": int,
                "nb_analyses_eau": int,
                "derniere_analyse": str (date)
            }
        """
        curseur = self.connexion.cursor()

        curseur.execute("SELECT COUNT(*) FROM sites")
        nb_sites = curseur.fetchone()[0]

        curseur.execute("SELECT COUNT(*) FROM analyses")
        nb_analyses = curseur.fetchone()[0]

        curseur.execute("SELECT COUNT(*) FROM analyses WHERE type_milieu = 'sol'")
        nb_sol = curseur.fetchone()[0]

        curseur.execute("SELECT COUNT(*) FROM analyses WHERE type_milieu = 'eau'")
        nb_eau = curseur.fetchone()[0]

        curseur.execute("SELECT MAX(date_prelevement) FROM analyses")
        derniere = curseur.fetchone()[0] or "—"

        return {
            "nb_sites": nb_sites,
            "nb_analyses": nb_analyses,
            "nb_analyses_sol": nb_sol,
            "nb_analyses_eau": nb_eau,
            "derniere_analyse": derniere,
        }

    def fermer(self):
        """Ferme proprement la connexion à la base de données."""
        if self.connexion:
            self.connexion.close()
