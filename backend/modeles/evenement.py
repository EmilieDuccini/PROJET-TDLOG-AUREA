from db import get_db
from modeles import post
from modeles.visibilite import est_amie

# Une amie de la lectrice, sauf si la lectrice l'a mise en sourdine.
PAR_UNE_AMIE = (
    f"({est_amie('participation.utilisatrice_id')} AND participation.utilisatrice_id NOT IN "
    "(SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi))"
)

# Celles qui viennent à un événement, sans la lectrice, ni celles avec qui il y a une sourdine.
LES_AUTRES = (
    "SELECT utilisatrice.id, utilisatrice.nom, utilisatrice.photo, utilisatrice.ecole, utilisatrice.promo "
    "FROM participation JOIN utilisatrice ON utilisatrice.id = participation.utilisatrice_id "
    "WHERE participation.post_id = :post AND utilisatrice.id <> :moi "
    "AND NOT EXISTS (SELECT 1 FROM sourdine "
    "WHERE (utilisatrice_id = :moi AND masquee_id = utilisatrice.id) "
    "OR (utilisatrice_id = utilisatrice.id AND masquee_id = :moi)) "
)


def lister_a_venir(lectrice_id, maintenant, officiel=None, avec_amies=False, seule=False, limite=60):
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
    if seule:
        requete += (
            "AND EXISTS (SELECT 1 FROM participation WHERE participation.post_id = post.id "
            "AND participation.utilisatrice_id = :moi AND participation.seule = 1) "
        )
    requete += "ORDER BY evenement.date_evenement, post.id LIMIT :limite"
    return get_db().execute(requete, {
        "moi": lectrice_id, "maintenant": maintenant, "officiel": officiel, "limite": limite,
    }).fetchall()


def participer(post_id, utilisatrice_id):
    """« J'y vais », sans dire que je viens seule (ou en ne le disant plus)."""
    connexion = get_db()
    connexion.execute(
        "INSERT INTO participation (post_id, utilisatrice_id) VALUES (?, ?) "
        "ON CONFLICT (post_id, utilisatrice_id) DO UPDATE SET seule = 0",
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
        "SELECT utilisatrice.id, utilisatrice.nom, utilisatrice.photo FROM participation "
        "JOIN utilisatrice ON utilisatrice.id = participation.utilisatrice_id "
        f"WHERE participation.post_id = :post AND {PAR_UNE_AMIE} ORDER BY utilisatrice.nom",
        {"post": post_id, "moi": lectrice_id},
    ).fetchall()


def venir_seule(post_id, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO participation (post_id, utilisatrice_id, seule) VALUES (?, ?, 1) "
        "ON CONFLICT (post_id, utilisatrice_id) DO UPDATE SET seule = 1",
        (post_id, utilisatrice_id),
    )
    connexion.commit()


def vient_seule(post_id, utilisatrice_id):
    return get_db().execute(
        "SELECT 1 FROM participation WHERE post_id = ? AND utilisatrice_id = ? AND seule = 1",
        (post_id, utilisatrice_id),
    ).fetchone() is not None


def lister_seules(post_id, lectrice_id):
    """Les autres filles qui viennent seules.

    Toujours vide si la lectrice n'a pas dit qu'elle venait seule elle aussi : savoir
    qui sera seule, et où, ne regarde que celles qui sont dans le même cas.
    """
    return get_db().execute(
        LES_AUTRES
        + "AND participation.seule = 1 "
        "AND EXISTS (SELECT 1 FROM participation AS mienne WHERE mienne.post_id = :post "
        "AND mienne.utilisatrice_id = :moi AND mienne.seule = 1) "
        "ORDER BY utilisatrice.nom",
        {"post": post_id, "moi": lectrice_id},
    ).fetchall()


def etat_seule(post_id, lectrice_id):
    """Est-ce que je viens seule, et combien d'autres filles sont dans le même cas."""
    return {
        "seule": vient_seule(post_id, lectrice_id),
        "seules": len(lister_seules(post_id, lectrice_id)),
    }


def lister_autres(post_id, lectrice_id):
    """Toutes les autres filles qui viennent, mes amies d'abord. Rien n'y dit qui vient seule."""
    return get_db().execute(
        LES_AUTRES + f"ORDER BY {est_amie('utilisatrice.id')} DESC, utilisatrice.nom",
        {"post": post_id, "moi": lectrice_id},
    ).fetchall()


def compter(post_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM participation WHERE post_id = ?", (post_id,)
    ).fetchone()["n"]
