"""Demandes d'amitié faites depuis l'onglet Rencontres.

Chaque ligne est le choix d'une personne sur une autre : « amie » ou « passer ».
Un « passer » ne sort jamais d'ici : personne ne peut savoir qu'on a passé son profil.
Deux choix « amie » en face à face font deux amies.
"""
from db import get_db

PROFIL = (
    "SELECT autre.id, autre.nom, autre.ecole, autre.promo, autre.photo, autre.email, autre.prive, "
    "recu.vue "
    "FROM rencontre AS recu JOIN utilisatrice AS autre ON autre.id = recu.auteur_id "
    "WHERE recu.cible_id = :moi AND recu.choix = 'amie' "
    "AND autre.id NOT IN (SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi) "
)
RECIPROQUE = (
    "EXISTS (SELECT 1 FROM rencontre AS mien WHERE mien.auteur_id = :moi "
    "AND mien.cible_id = recu.auteur_id AND mien.choix = 'amie') "
)
# J'ai passé son profil après sa demande : j'ai déjà répondu, on ne me la remontre pas.
DEJA_PASSEE = (
    "EXISTS (SELECT 1 FROM rencontre AS mien WHERE mien.auteur_id = :moi "
    "AND mien.cible_id = recu.auteur_id AND mien.choix = 'passer' "
    "AND mien.date_creation >= recu.date_creation) "
)


def choisir(moi, cible_id, choix):
    """Enregistre le choix et dit si les deux personnes sont amies. Passer n'annule pas une demande."""
    connexion = get_db()
    with connexion:
        connexion.execute(
            "INSERT INTO rencontre (auteur_id, cible_id, choix) VALUES (?, ?, ?) "
            "ON CONFLICT (auteur_id, cible_id) DO UPDATE SET choix = excluded.choix, vue = 0, "
            "date_creation = datetime('now') WHERE rencontre.choix = 'passer'",
            (moi, cible_id, choix),
        )
        connexion.execute(
            "UPDATE rencontre SET vue = 1 WHERE auteur_id = ? AND cible_id = ?", (cible_id, moi)
        )
    return choix == "amie" and a_demande(cible_id, moi)


def retirer(moi, amie_id):
    """Fin de l'amitié. Sa demande reste notée comme « déjà passée » : elle ne revient pas."""
    connexion = get_db()
    with connexion:
        connexion.execute(
            "UPDATE rencontre SET choix = 'passer', date_creation = datetime('now') "
            "WHERE auteur_id = ? AND cible_id = ? AND choix = 'amie'",
            (moi, amie_id),
        )
        connexion.execute(
            "UPDATE rencontre SET vue = 1 WHERE auteur_id = ? AND cible_id = ?", (amie_id, moi)
        )


def etat(moi, autre_id):
    """« amies », « envoyee », « recue » ou None. Ne dit jamais que l'autre a passé mon profil."""
    if a_demande(moi, autre_id):
        return "amies" if a_demande(autre_id, moi) else "envoyee"
    recue = get_db().execute(
        "SELECT 1 FROM rencontre AS recu WHERE recu.auteur_id = :autre AND recu.cible_id = :moi "
        "AND recu.choix = 'amie' AND NOT " + DEJA_PASSEE, {"moi": moi, "autre": autre_id}
    ).fetchone()
    return "recue" if recue else None


def a_demande(auteur_id, cible_id):
    return get_db().execute(
        "SELECT 1 FROM rencontre WHERE auteur_id = ? AND cible_id = ? AND choix = 'amie'",
        (auteur_id, cible_id),
    ).fetchone() is not None


def annuler(moi, cible_id):
    connexion = get_db()
    connexion.execute("DELETE FROM rencontre WHERE auteur_id = ? AND cible_id = ?", (moi, cible_id))
    connexion.commit()


def compter_passees(moi):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM rencontre WHERE auteur_id = ? AND choix = 'passer'", (moi,)
    ).fetchone()["n"]


def revoir_passees(moi):
    connexion = get_db()
    connexion.execute("DELETE FROM rencontre WHERE auteur_id = ? AND choix = 'passer'", (moi,))
    connexion.commit()


def demandes_recues(moi):
    return get_db().execute(
        PROFIL + "AND NOT " + RECIPROQUE + "AND NOT " + DEJA_PASSEE
        + "ORDER BY recu.date_creation DESC, autre.id", {"moi": moi}
    ).fetchall()


def lister_amies(moi):
    return get_db().execute(
        PROFIL + "AND " + RECIPROQUE + "ORDER BY autre.nom", {"moi": moi}
    ).fetchall()


def compter_nouvelles(moi):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM (" + PROFIL + "AND recu.vue = 0)", {"moi": moi}
    ).fetchone()["n"]


def marquer_vues(moi):
    connexion = get_db()
    connexion.execute("UPDATE rencontre SET vue = 1 WHERE cible_id = ? AND choix = 'amie'", (moi,))
    connexion.commit()
