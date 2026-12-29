"""Photos qui décrivent une personne, en plus de sa photo de profil."""
from db import get_db

PHOTOS_PAR_TYPE = 5
# Pour chaque type : ce qu'on demande à celle qui ajoute, puis ce que lisent les autres sur son profil.
TYPES = {
    "passion": ("Ta passion", "Passion"),
    "endroit": ("Ton endroit préféré", "Endroit préféré"),
    "action": ("Toi en action", "En action"),
    "souvenir": ("Un beau souvenir", "Souvenirs"),
    "animal": ("Ton animal", "Animal"),
    "projet": ("Ton dernier projet", "Projet"),
}
# Les photos ajoutées avant que les types existent n'en ont pas : elles vont à la fin.
SANS_TYPE = ("Autres photos", "Autres")


def lister(utilisatrice_id):
    """Ses photos, rangées par type, puis de la plus ancienne à la plus récente."""
    lignes = get_db().execute(
        "SELECT id, fichier, legende, type FROM photo_profil WHERE utilisatrice_id = ? ORDER BY id",
        (utilisatrice_id,),
    ).fetchall()
    ordre = list(TYPES)
    return sorted(lignes, key=lambda l: ordre.index(l["type"]) if l["type"] in TYPES else len(ordre))


def ajouter(utilisatrice_id, type_photo, photos):
    """photos : des couples (fichier, légende). Renvoie leurs numéros."""
    connexion = get_db()
    identifiants = [
        connexion.execute(
            "INSERT INTO photo_profil (utilisatrice_id, type, fichier, legende) VALUES (?, ?, ?, ?)",
            (utilisatrice_id, type_photo, fichier, legende),
        ).lastrowid
        for fichier, legende in photos
    ]
    connexion.commit()
    return identifiants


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
