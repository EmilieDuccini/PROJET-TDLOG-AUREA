"""Photos qui décrivent une personne, en plus de sa photo de profil."""
from db import get_db

PHOTOS_MAX = 6


def lister(utilisatrice_id):
    return get_db().execute(
        "SELECT id, fichier, legende FROM photo_profil WHERE utilisatrice_id = ? ORDER BY id",
        (utilisatrice_id,),
    ).fetchall()


def ajouter(utilisatrice_id, fichier, legende=None):
    connexion = get_db()
    curseur = connexion.execute(
        "INSERT INTO photo_profil (utilisatrice_id, fichier, legende) VALUES (?, ?, ?)",
        (utilisatrice_id, fichier, legende),
    )
    connexion.commit()
    return curseur.lastrowid


def supprimer(identifiant, utilisatrice_id):
    """Supprime la photo et renvoie le nom du fichier à effacer, ou None si elle n'est pas à elle."""
    connexion = get_db()
    ligne = connexion.execute(
        "SELECT fichier FROM photo_profil WHERE id = ? AND utilisatrice_id = ?",
        (identifiant, utilisatrice_id),
    ).fetchone()
    if ligne is None:
        return None
    connexion.execute("DELETE FROM photo_profil WHERE id = ?", (identifiant,))
    connexion.commit()
    return ligne["fichier"]


def marquer_proposees(utilisatrice_id):
    """La page d'ajout de photos ne s'ouvre toute seule qu'à la première visite de Rencontres."""
    connexion = get_db()
    connexion.execute(
        "UPDATE utilisatrice SET photos_proposees = 1 WHERE id = ?", (utilisatrice_id,)
    )
    connexion.commit()
