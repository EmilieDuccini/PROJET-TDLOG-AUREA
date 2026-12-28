from db import get_db
from modeles import post
from modeles.visibilite import est_amie

# Une amie de la lectrice, sauf si la lectrice l'a mise en sourdine.
PAR_UNE_AMIE = (
    f"({est_amie('participation.utilisatrice_id')} AND participation.utilisatrice_id NOT IN "
    "(SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi))"
)


def lister_a_venir(lectrice_id, maintenant, officiel=None, avec_amies=False, limite=60):
    requete = (
        post.SELECTION
        + "WHERE post.type = 'evenement' AND evenement.date_evenement >= :maintenant AND "
        + post.VISIBLE
    )
    if officiel is not None:
        requete += "AND evenement.officiel = :officiel "
    if avec_amies:
        requete += (
            "AND EXISTS (SELECT 1 FROM participation "
            f"WHERE participation.post_id = post.id AND {PAR_UNE_AMIE}) "
        )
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


def lister_amies(post_id, lectrice_id):
    """Les amies de la lectrice qui se sont dites intéressées."""
    return get_db().execute(
        "SELECT utilisatrice.nom FROM participation "
        "JOIN utilisatrice ON utilisatrice.id = participation.utilisatrice_id "
        f"WHERE participation.post_id = :post AND {PAR_UNE_AMIE} ORDER BY utilisatrice.nom",
        {"post": post_id, "moi": lectrice_id},
    ).fetchall()


def compter(post_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM participation WHERE post_id = ?", (post_id,)
    ).fetchone()["n"]
