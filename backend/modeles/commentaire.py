from db import get_db

SELECTION = (
    "SELECT commentaire.id, commentaire.auteur_id, commentaire.contenu, "
    "commentaire.date_creation, utilisatrice.nom AS auteur_nom, "
    "utilisatrice.photo AS auteur_photo, "
    "(post.anonyme = 1 AND post.auteur_id = commentaire.auteur_id) AS autrice_anonyme "
    "FROM commentaire JOIN utilisatrice ON utilisatrice.id = commentaire.auteur_id "
    "JOIN post ON post.id = commentaire.post_id "
)


def lister(post_id):
    return get_db().execute(
        SELECTION + "WHERE commentaire.post_id = ? ORDER BY commentaire.id", (post_id,)
    ).fetchall()


def trouver_par_id(identifiant):
    return get_db().execute(
        SELECTION + "WHERE commentaire.id = ?", (identifiant,)
    ).fetchone()


def creer(post_id, auteur_id, contenu):
    connexion = get_db()
    curseur = connexion.execute(
        "INSERT INTO commentaire (post_id, auteur_id, contenu) VALUES (?, ?, ?)",
        (post_id, auteur_id, contenu),
    )
    connexion.commit()
    return curseur.lastrowid


def supprimer(identifiant, auteur_id):
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM commentaire WHERE id = ? AND auteur_id = ?",
        (identifiant, auteur_id),
    )
    connexion.commit()
    return curseur.rowcount > 0
