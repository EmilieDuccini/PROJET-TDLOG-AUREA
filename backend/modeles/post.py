from db import get_db


# Le premier paramètre est toujours l'utilisatrice qui regarde (pour aime_par_moi).
SELECTION = (
    "SELECT post.id, post.auteur_id, post.contenu, post.avec_photo, post.couleur_photo, "
    "post.nb_likes + (SELECT COUNT(*) FROM aime WHERE aime.post_id = post.id) AS nb_likes, "
    "EXISTS (SELECT 1 FROM aime WHERE aime.post_id = post.id "
    "AND aime.utilisatrice_id = ?) AS aime_par_moi, "
    "(SELECT COUNT(*) FROM commentaire WHERE commentaire.post_id = post.id) "
    "AS nb_commentaires, post.date_creation, "
    "utilisatrice.nom AS auteur_nom, "
    "utilisatrice.ecole AS auteur_ecole, "
    "utilisatrice.promo AS auteur_promo, "
    "utilisatrice.photo AS auteur_photo "
    "FROM post JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
)


def lister(lectrice_id, avant_id=None, limite=5):
    requete = SELECTION
    parametres = [lectrice_id]
    if avant_id is not None:
        requete += "WHERE post.id < ? "
        parametres.append(avant_id)
    requete += "ORDER BY post.id DESC LIMIT ?"
    parametres.append(limite)
    return get_db().execute(requete, parametres).fetchall()


def trouver(lectrice_id, identifiant):
    return get_db().execute(
        SELECTION + "WHERE post.id = ?", (lectrice_id, identifiant)
    ).fetchone()


def lister_par_auteur(auteur_id):
    return get_db().execute(
        "SELECT id, contenu, avec_photo, couleur_photo, date_creation "
        "FROM post WHERE auteur_id = ? ORDER BY id DESC",
        (auteur_id,),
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


def existe(identifiant):
    return get_db().execute(
        "SELECT 1 FROM post WHERE id = ?", (identifiant,)
    ).fetchone() is not None


def aimer(identifiant, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO aime (post_id, utilisatrice_id) VALUES (?, ?) "
        "ON CONFLICT (post_id, utilisatrice_id) DO NOTHING",
        (identifiant, utilisatrice_id),
    )
    connexion.commit()


def ne_plus_aimer(identifiant, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "DELETE FROM aime WHERE post_id = ? AND utilisatrice_id = ?",
        (identifiant, utilisatrice_id),
    )
    connexion.commit()


def compter_likes(identifiant):
    return get_db().execute(
        "SELECT nb_likes + (SELECT COUNT(*) FROM aime WHERE aime.post_id = post.id) AS n "
        "FROM post WHERE id = ?",
        (identifiant,),
    ).fetchone()["n"]
