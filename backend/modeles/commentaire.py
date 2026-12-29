from db import get_db

SELECTION = (
    "SELECT commentaire.id, commentaire.post_id, commentaire.auteur_id, commentaire.contenu, "
    "commentaire.date_creation, commentaire.parent_id, commentaire.reponse_a_id, "
    "utilisatrice.nom AS auteur_nom, "
    "utilisatrice.photo AS auteur_photo, "
    "(post.anonyme = 1 AND post.auteur_id = commentaire.auteur_id) AS autrice_anonyme, "
    "citee.nom AS reponse_a_nom, "
    "(post.anonyme = 1 AND post.auteur_id = commentaire.reponse_a_id) AS reponse_a_anonyme "
    "FROM commentaire JOIN utilisatrice ON utilisatrice.id = commentaire.auteur_id "
    "JOIN post ON post.id = commentaire.post_id "
    "LEFT JOIN utilisatrice AS citee ON citee.id = commentaire.reponse_a_id "
)


def lister(post_id):
    return get_db().execute(
        SELECTION + "WHERE commentaire.post_id = ? ORDER BY commentaire.id", (post_id,)
    ).fetchall()


def dernier(post_id):
    """Le dernier commentaire. Pas une réponse à un autre : seule, on ne la comprendrait pas."""
    return get_db().execute(
        SELECTION + "WHERE commentaire.post_id = ? AND commentaire.parent_id IS NULL ORDER BY commentaire.id DESC LIMIT 1", (post_id,)
    ).fetchone()


def trouver_par_id(identifiant):
    return get_db().execute(
        SELECTION + "WHERE commentaire.id = ?", (identifiant,)
    ).fetchone()


def creer(post_id, auteur_id, contenu, cible=None):
    """cible : le commentaire auquel on répond, tel que rendu par trouver_par_id.

    Répondre à une réponse ne crée pas de nouveau niveau : on la range sous le même
    commentaire, et on retient à qui elle s'adresse pour afficher le « @ ».
    """
    parent_id = reponse_a_id = None
    if cible is not None and cible["parent_id"] is None:
        parent_id = cible["id"]
    elif cible is not None:
        parent_id, reponse_a_id = cible["parent_id"], cible["auteur_id"]
    connexion = get_db()
    curseur = connexion.execute(
        "INSERT INTO commentaire (post_id, auteur_id, contenu, parent_id, reponse_a_id) "
        "VALUES (?, ?, ?, ?, ?)",
        (post_id, auteur_id, contenu, parent_id, reponse_a_id),
    )
    connexion.commit()
    return curseur.lastrowid


def supprimer(identifiant, auteur_id):
    """Les réponses rangées sous un commentaire partent avec lui (ON DELETE CASCADE)."""
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM commentaire WHERE id = ? AND auteur_id = ?",
        (identifiant, auteur_id),
    )
    connexion.commit()
    return curseur.rowcount > 0
