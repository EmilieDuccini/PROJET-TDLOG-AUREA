from db import get_db


def lister(avant_id=None, limite=5):
    requete = (
        "SELECT post.id, post.auteur_id, post.contenu, post.avec_photo, post.couleur_photo, "
        "post.nb_likes, post.nb_commentaires, post.date_creation, "
        "utilisatrice.nom AS auteur_nom, "
        "utilisatrice.ecole AS auteur_ecole, "
        "utilisatrice.promo AS auteur_promo "
        "FROM post JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
    )
    parametres = []
    if avant_id is not None:
        requete += "WHERE post.id < ? "
        parametres.append(avant_id)
    requete += "ORDER BY post.id DESC LIMIT ?"
    parametres.append(limite)
    return get_db().execute(requete, parametres).fetchall()


def lister_par_auteur(auteur_id, limite=30):
    return get_db().execute(
        "SELECT id, contenu, avec_photo, couleur_photo, date_creation "
        "FROM post WHERE auteur_id = ? ORDER BY id DESC LIMIT ?",
        (auteur_id, limite),
    ).fetchall()


def compter_par_auteur(auteur_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM post WHERE auteur_id = ?", (auteur_id,)
    ).fetchone()["n"]


def creer(auteur_id, contenu, avec_photo=False, couleur_photo=None,
          nb_likes=0, nb_commentaires=0, date_creation=None):
    connexion = get_db()
    if date_creation is None:
        curseur = connexion.execute(
            "INSERT INTO post (auteur_id, contenu, avec_photo, couleur_photo, "
            "nb_likes, nb_commentaires) VALUES (?, ?, ?, ?, ?, ?)",
            (auteur_id, contenu, int(avec_photo), couleur_photo,
             nb_likes, nb_commentaires),
        )
    else:
        curseur = connexion.execute(
            "INSERT INTO post (auteur_id, contenu, avec_photo, couleur_photo, "
            "nb_likes, nb_commentaires, date_creation) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (auteur_id, contenu, int(avec_photo), couleur_photo,
             nb_likes, nb_commentaires, date_creation),
        )
    connexion.commit()
    return curseur.lastrowid


def supprimer(identifiant, auteur_id):
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM post WHERE id = ? AND auteur_id = ?",
        (identifiant, auteur_id),
    )
    connexion.commit()
    return curseur.rowcount > 0
