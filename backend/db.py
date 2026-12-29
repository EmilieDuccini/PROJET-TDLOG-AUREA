import sqlite3
import unicodedata
from pathlib import Path

from flask import current_app, g


def simplifier(texte):
    if texte is None:
        return ""
    decompose = unicodedata.normalize("NFD", str(texte).lower())
    return "".join(lettre for lettre in decompose if not unicodedata.combining(lettre))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.create_function("simplifier", 1, simplifier, deterministic=True)
    return g.db


def close_db(erreur=None):
    connexion = g.pop("db", None)
    if connexion is not None:
        connexion.close()


def ajouter_colonne_si_absente(connexion, table, colonne, definition):
    colonnes = [ligne["name"] for ligne in connexion.execute(f"PRAGMA table_info({table})")]
    if colonne in colonnes:
        return False
    connexion.execute(f"ALTER TABLE {table} ADD COLUMN {colonne} {definition}")
    return True


def retirer_comptes_prives(connexion):
    """Le réglage « compte privé » a existé quelque temps, et tous les profils sont publics depuis.

    Ce qu'il cachait reste caché : on le réserve aux amies au lieu de le dévoiler.
    """
    colonnes = [ligne["name"] for ligne in connexion.execute("PRAGMA table_info(utilisatrice)")]
    if "prive" not in colonnes:
        return
    privees = "(SELECT id FROM utilisatrice WHERE prive = 1)"
    connexion.execute(
        "UPDATE post SET visibilite = 'amies' "
        f"WHERE type = 'classique' AND anonyme = 0 AND auteur_id IN {privees}"
    )
    connexion.execute(f"UPDATE vetement SET visibilite = 'amies' WHERE proprietaire_id IN {privees}")
    # Sans contact choisi, c'est l'adresse du compte qui s'affiche : elle aussi était cachée.
    connexion.execute(
        "INSERT INTO contact (utilisatrice_id, type, valeur, visibilite) "
        "SELECT id, 'email', email, 'amies' FROM utilisatrice "
        "WHERE prive = 1 AND id NOT IN (SELECT utilisatrice_id FROM contact)"
    )
    connexion.execute("UPDATE utilisatrice SET prive = 0")


def init_db():
    from modeles.interet import charger_catalogue

    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    connexion = get_db()
    connexion.executescript(schema)
    ajouter_colonne_si_absente(connexion, "utilisatrice", "description", "TEXT")
    ajouter_colonne_si_absente(connexion, "utilisatrice", "photo", "TEXT")
    ajouter_colonne_si_absente(connexion, "utilisatrice", "telephone", "TEXT")
    ajouter_colonne_si_absente(connexion, "utilisatrice", "officielle", "INTEGER NOT NULL DEFAULT 0")
    ajouter_colonne_si_absente(connexion, "utilisatrice", "photos_proposees", "INTEGER NOT NULL DEFAULT 0")
    ajouter_colonne_si_absente(connexion, "post", "photo", "TEXT")
    ajouter_colonne_si_absente(connexion, "post", "type", "TEXT NOT NULL DEFAULT 'classique'")
    ajouter_colonne_si_absente(connexion, "post", "anonyme", "INTEGER NOT NULL DEFAULT 0")
    ajouter_colonne_si_absente(connexion, "participation", "seule", "INTEGER NOT NULL DEFAULT 0")
    ajouter_colonne_si_absente(
        connexion, "commentaire", "parent_id", "INTEGER REFERENCES commentaire (id) ON DELETE CASCADE"
    )
    ajouter_colonne_si_absente(
        connexion, "commentaire", "reponse_a_id", "INTEGER REFERENCES utilisatrice (id) ON DELETE SET NULL"
    )
    ajouter_colonne_si_absente(connexion, "photo_profil", "type", "TEXT")
    for table in ("post", "vetement"):
        ajouter_colonne_si_absente(connexion, table, "visibilite", "TEXT NOT NULL DEFAULT 'toutes'")
    for table in ("entraide", "aide"):
        ajouter_colonne_si_absente(connexion, table, "contact_type", "TEXT")
        ajouter_colonne_si_absente(connexion, table, "contact_valeur", "TEXT")
    ajouter_colonne_si_absente(connexion, "aide", "reponse_type", "TEXT")
    ajouter_colonne_si_absente(connexion, "aide", "reponse_valeur", "TEXT")
    ajouter_colonne_si_absente(connexion, "aide", "vue_aidante", "INTEGER NOT NULL DEFAULT 1")
    if ajouter_colonne_si_absente(connexion, "aide", "acceptee", "INTEGER NOT NULL DEFAULT 0"):
        # Répondre à une demande de la roue donnait déjà le nom de la demandeuse.
        connexion.execute(
            "UPDATE aide SET acceptee = 1 "
            "WHERE post_id IN (SELECT post_id FROM entraide WHERE besoin IS NOT NULL)"
        )
    if ajouter_colonne_si_absente(connexion, "contact", "visibilite", "TEXT NOT NULL DEFAULT 'toutes'"):
        # Les numéros donnés avant ce réglage passent du côté le plus prudent.
        connexion.execute(
            "UPDATE contact SET visibilite = 'amies' WHERE type IN ('telephone', 'whatsapp')"
        )
    retirer_comptes_prives(connexion)
    charger_catalogue(connexion)
    connexion.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
