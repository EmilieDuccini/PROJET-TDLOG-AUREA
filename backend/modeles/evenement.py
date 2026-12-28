from db import get_db
from modeles import post


def lister_a_venir(lectrice_id, maintenant, officiel=None, limite=60):
    requete = (
        post.SELECTION
        + "WHERE post.type = 'evenement' AND evenement.date_evenement >= :maintenant AND "
        + post.VISIBLE
    )
    if officiel is not None:
        requete += "AND evenement.officiel = :officiel "
    requete += "ORDER BY evenement.date_evenement, post.id LIMIT :limite"
    return get_db().execute(requete, {
        "moi": lectrice_id, "maintenant": maintenant, "officiel": officiel, "limite": limite,
    }).fetchall()


def participer(post_id, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO participation (post_id, utilisatrice_id) VALUES (?, ?) "
        "ON CONFLICT (post_id, utilisatrice_id) DO NOTHING",
        (post_id, utilisatrice_id),
    )
    connexion.commit()


def ne_plus_participer(post_id, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "DELETE FROM participation WHERE post_id = ? AND utilisatrice_id = ?",
        (post_id, utilisatrice_id),
    )
    connexion.commit()


def compter(post_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM participation WHERE post_id = ?", (post_id,)
    ).fetchone()["n"]
