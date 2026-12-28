import sqlite3
from pathlib import Path

from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(erreur=None):
    connexion = g.pop("db", None)
    if connexion is not None:
        connexion.close()


def ajouter_colonne_si_absente(connexion, table, colonne, definition):
    colonnes = [ligne["name"] for ligne in connexion.execute(f"PRAGMA table_info({table})")]
    if colonne not in colonnes:
        connexion.execute(f"ALTER TABLE {table} ADD COLUMN {colonne} {definition}")


def init_db():
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    connexion = get_db()
    connexion.executescript(schema)
    ajouter_colonne_si_absente(connexion, "utilisatrice", "description", "TEXT")
    ajouter_colonne_si_absente(connexion, "utilisatrice", "photo", "TEXT")
    connexion.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
