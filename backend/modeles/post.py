from db import get_db


SELECTION = """
    SELECT post.id, post.auteur_id, post.contenu, post.avec_photo, post.couleur_photo,
        post.photo, post.type, post.anonyme, post.date_creation,
        post.nb_likes + (SELECT COUNT(*) FROM aime WHERE aime.post_id = post.id) AS nb_likes,
        EXISTS (SELECT 1 FROM aime WHERE aime.post_id = post.id
            AND aime.utilisatrice_id = :moi) AS aime_par_moi,
        (SELECT COUNT(*) FROM commentaire WHERE commentaire.post_id = post.id) AS nb_commentaires,
        EXISTS (SELECT 1 FROM sauvegarde WHERE sauvegarde.post_id = post.id
            AND sauvegarde.utilisatrice_id = :moi) AS enregistre_par_moi,
        utilisatrice.nom AS auteur_nom, utilisatrice.ecole AS auteur_ecole,
        utilisatrice.promo AS auteur_promo, utilisatrice.photo AS auteur_photo,
        utilisatrice.telephone AS auteur_telephone,
        COALESCE(evenement.titre, entraide.titre) AS titre,
        COALESCE(evenement.lieu, entraide.lieu) AS lieu,
        evenement.date_evenement, evenement.officiel, evenement.organisateur, evenement.avec_bouton,
        (SELECT COUNT(*) FROM participation WHERE participation.post_id = post.id) AS nb_participantes,
        EXISTS (SELECT 1 FROM participation WHERE participation.post_id = post.id
            AND participation.utilisatrice_id = :moi) AS participe,
        entraide.date_besoin, entraide.besoin, entraide.resolue,
        (SELECT COUNT(*) FROM aide WHERE aide.post_id = post.id) AS nb_aides,
        EXISTS (SELECT 1 FROM aide WHERE aide.post_id = post.id
            AND aide.aidante_id = :moi) AS aidee_par_moi
    FROM post
    JOIN utilisatrice ON utilisatrice.id = post.auteur_id
    LEFT JOIN evenement ON evenement.post_id = post.id
    LEFT JOIN entraide ON entraide.post_id = post.id
"""

VISIBLE = """
    (post.anonyme = 1 OR post.auteur_id NOT IN
        (SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi))
"""


def lister(lectrice_id, avant_id=None, limite=5, type_post=None):
    requete = SELECTION + "WHERE entraide.besoin IS NULL AND " + VISIBLE
    if avant_id is not None:
        requete += "AND post.id < :avant "
    if type_post is not None:
        requete += "AND post.type = :type "
    requete += "ORDER BY post.id DESC LIMIT :limite"
    return get_db().execute(requete, {
        "moi": lectrice_id, "avant": avant_id, "type": type_post, "limite": limite,
    }).fetchall()


def trouver(lectrice_id, identifiant):
    return get_db().execute(
        SELECTION + "WHERE post.id = :id", {"moi": lectrice_id, "id": identifiant}
    ).fetchone()


def lister_par_auteur(auteur_id, avec_anonymes=False):
    return get_db().execute(
        "SELECT post.id, post.contenu, post.avec_photo, post.couleur_photo, post.photo, "
        "post.type, post.anonyme, post.date_creation, "
        "COALESCE(evenement.titre, entraide.titre) AS titre, "
        "COALESCE(evenement.lieu, entraide.lieu) AS lieu, "
        "evenement.date_evenement, evenement.officiel, entraide.resolue "
        "FROM post LEFT JOIN evenement ON evenement.post_id = post.id "
        "LEFT JOIN entraide ON entraide.post_id = post.id "
        "WHERE post.auteur_id = ? AND entraide.besoin IS NULL AND post.anonyme <= ? "
        "ORDER BY post.id DESC",
        (auteur_id, int(avec_anonymes)),
    ).fetchall()


def inserer(connexion, table, valeurs):
    colonnes = ", ".join(valeurs)
    trous = ", ".join(f":{colonne}" for colonne in valeurs)
    return connexion.execute(f"INSERT INTO {table} ({colonnes}) VALUES ({trous})", valeurs)


def creer(auteur_id, contenu, avec_photo=False, couleur_photo=None,
          nb_likes=0, nb_commentaires=0, date_creation=None, photo=None,
          anonyme=False, evenement=None, entraide=None, mentions=()):
    connexion = get_db()
    valeurs = {
        "auteur_id": auteur_id,
        "contenu": contenu,
        "avec_photo": int(avec_photo or photo is not None),
        "couleur_photo": couleur_photo,
        "photo": photo,
        "type": "evenement" if evenement else "entraide" if entraide else "classique",
        "anonyme": int(anonyme),
        "nb_likes": nb_likes,
        "nb_commentaires": nb_commentaires,
    }
    if date_creation is not None:
        valeurs["date_creation"] = date_creation
    with connexion:
        identifiant = inserer(connexion, "post", valeurs).lastrowid
        if evenement:
            inserer(connexion, "evenement", {"post_id": identifiant, **evenement})
        if entraide:
            inserer(connexion, "entraide", {"post_id": identifiant, **entraide})
        for utilisatrice_id in mentions:
            inserer(connexion, "mention", {
                "post_id": identifiant, "utilisatrice_id": utilisatrice_id,
            })
    return identifiant


def lister_mentions(identifiant):
    return get_db().execute(
        "SELECT utilisatrice.id, utilisatrice.nom FROM mention "
        "JOIN utilisatrice ON utilisatrice.id = mention.utilisatrice_id "
        "WHERE mention.post_id = ?",
        (identifiant,),
    ).fetchall()


def photo_de(identifiant):
    ligne = get_db().execute(
        "SELECT photo FROM post WHERE id = ?", (identifiant,)
    ).fetchone()
    return None if ligne is None else ligne["photo"]


def photo_encore_utilisee(nom_fichier):
    return get_db().execute(
        "SELECT 1 FROM post WHERE photo = ?", (nom_fichier,)
    ).fetchone() is not None


def enregistrer(identifiant, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO sauvegarde (post_id, utilisatrice_id) VALUES (?, ?) "
        "ON CONFLICT (post_id, utilisatrice_id) DO NOTHING",
        (identifiant, utilisatrice_id),
    )
    connexion.commit()


def ne_plus_enregistrer(identifiant, utilisatrice_id):
    connexion = get_db()
    connexion.execute(
        "DELETE FROM sauvegarde WHERE post_id = ? AND utilisatrice_id = ?",
        (identifiant, utilisatrice_id),
    )
    connexion.commit()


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
