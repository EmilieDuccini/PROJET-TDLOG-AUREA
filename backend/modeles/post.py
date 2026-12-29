from db import get_db
from modeles.visibilite import POST_AUTORISE, POST_RESERVE, est_amie


SELECTION = f"""
    SELECT post.id, post.auteur_id, post.contenu, post.avec_photo, post.couleur_photo,
        post.photo, post.type, post.anonyme, post.visibilite, {POST_RESERVE} AS reservee,
        post.date_creation,
        post.nb_likes + (SELECT COUNT(*) FROM aime WHERE aime.post_id = post.id) AS nb_likes,
        EXISTS (SELECT 1 FROM aime WHERE aime.post_id = post.id
            AND aime.utilisatrice_id = :moi) AS aime_par_moi,
        (SELECT COUNT(*) FROM commentaire WHERE commentaire.post_id = post.id) AS nb_commentaires,
        EXISTS (SELECT 1 FROM sauvegarde WHERE sauvegarde.post_id = post.id
            AND sauvegarde.utilisatrice_id = :moi) AS enregistre_par_moi,
        utilisatrice.nom AS auteur_nom, utilisatrice.ecole AS auteur_ecole,
        utilisatrice.promo AS auteur_promo, utilisatrice.photo AS auteur_photo,
        COALESCE(evenement.titre, entraide.titre) AS titre,
        COALESCE(evenement.lieu, entraide.lieu) AS lieu,
        evenement.date_evenement, evenement.officiel, evenement.organisateur, evenement.avec_bouton,
        (SELECT COUNT(*) FROM participation WHERE participation.post_id = post.id) AS nb_participantes,
        EXISTS (SELECT 1 FROM participation WHERE participation.post_id = post.id
            AND participation.utilisatrice_id = :moi) AS participe,
        entraide.date_besoin, entraide.besoin, entraide.resolue,
        (SELECT COUNT(*) FROM aide WHERE aide.post_id = post.id) AS nb_aides,
        EXISTS (SELECT 1 FROM aide WHERE aide.post_id = post.id
            AND aide.aidante_id = :moi) AS aidee_par_moi,
        EXISTS (SELECT 1 FROM aide WHERE aide.post_id = post.id
            AND aide.aidante_id = :moi AND aide.acceptee = 1) AS aide_acceptee
    FROM post
    JOIN utilisatrice ON utilisatrice.id = post.auteur_id
    LEFT JOIN evenement ON evenement.post_id = post.id
    LEFT JOIN entraide ON entraide.post_id = post.id
"""

VISIBLE = f"""
    {POST_AUTORISE} AND (post.anonyme = 1 OR post.auteur_id NOT IN
        (SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi))
"""

# Jamais les anonymes : dans ce filtre, on saurait que l'autrice est une amie.
D_UNE_AMIE = f"(post.anonyme = 0 AND {est_amie('post.auteur_id')})"


def lister(lectrice_id, avant_id=None, limite=5, type_post=None, amies_seulement=False,
           sans_les_miennes=False):
    requete = SELECTION + "WHERE entraide.besoin IS NULL AND " + VISIBLE
    if avant_id is not None:
        requete += "AND post.id < :avant "
    if type_post is not None:
        requete += "AND post.type = :type "
    if amies_seulement:
        requete += f"AND {D_UNE_AMIE} "
    if sans_les_miennes:
        requete += "AND post.auteur_id <> :moi "
    requete += "ORDER BY post.id DESC LIMIT :limite"
    return get_db().execute(requete, {
        "moi": lectrice_id, "avant": avant_id, "type": type_post, "limite": limite,
    }).fetchall()


def trouver(lectrice_id, identifiant):
    """La publication, ou None si elle n'existe pas ou si la lectrice n'a pas le droit de la voir."""
    return get_db().execute(
        SELECTION + f"WHERE post.id = :id AND {POST_AUTORISE}",
        {"moi": lectrice_id, "id": identifiant},
    ).fetchone()


# Ce qu'il faut pour dessiner une tuile du profil.
SELECTION_TUILE = f"""
    SELECT post.id, post.contenu, post.avec_photo, post.couleur_photo, post.photo,
        post.type, post.anonyme, {POST_RESERVE} AS reservee, post.date_creation,
        COALESCE(evenement.titre, entraide.titre) AS titre,
        COALESCE(evenement.lieu, entraide.lieu) AS lieu,
        evenement.date_evenement, evenement.officiel, entraide.resolue,
        (SELECT COUNT(*) FROM photo_post WHERE photo_post.post_id = post.id) AS photos_suivantes
    FROM post
    JOIN utilisatrice ON utilisatrice.id = post.auteur_id
    LEFT JOIN evenement ON evenement.post_id = post.id
    LEFT JOIN entraide ON entraide.post_id = post.id
"""


def lister_par_auteur(auteur_id, lectrice_id, avec_anonymes=False):
    return get_db().execute(
        SELECTION_TUILE
        + "WHERE post.auteur_id = :auteur AND entraide.besoin IS NULL AND post.anonyme <= :anonymes "
        f"AND {POST_AUTORISE} ORDER BY post.id DESC",
        {"auteur": auteur_id, "moi": lectrice_id, "anonymes": int(avec_anonymes)},
    ).fetchall()


def lister_enregistrees(lectrice_id):
    """Les publications que la lectrice a enregistrées et peut encore voir, la dernière en premier."""
    return get_db().execute(
        SELECTION_TUILE
        + "JOIN sauvegarde ON sauvegarde.post_id = post.id AND sauvegarde.utilisatrice_id = :moi "
        f"WHERE {VISIBLE} ORDER BY sauvegarde.date_creation DESC, sauvegarde.rowid DESC",
        {"moi": lectrice_id},
    ).fetchall()


def inserer(connexion, table, valeurs):
    colonnes = ", ".join(valeurs)
    trous = ", ".join(f":{colonne}" for colonne in valeurs)
    return connexion.execute(f"INSERT INTO {table} ({colonnes}) VALUES ({trous})", valeurs)


def creer(auteur_id, contenu, avec_photo=False, couleur_photo=None,
          nb_likes=0, nb_commentaires=0, date_creation=None, photos=(),
          anonyme=False, evenement=None, entraide=None, mentions=(), visibilite="toutes"):
    """photos : les noms de fichiers, dans l'ordre. La première sert de couverture."""
    connexion = get_db()
    valeurs = {
        "auteur_id": auteur_id,
        "contenu": contenu,
        "avec_photo": int(avec_photo or bool(photos)),
        "couleur_photo": couleur_photo,
        "photo": photos[0] if photos else None,
        "type": "evenement" if evenement else "entraide" if entraide else "classique",
        "anonyme": int(anonyme),
        "visibilite": visibilite,
        "nb_likes": nb_likes,
        "nb_commentaires": nb_commentaires,
    }
    if date_creation is not None:
        valeurs["date_creation"] = date_creation
    with connexion:
        identifiant = inserer(connexion, "post", valeurs).lastrowid
        for rang, fichier in enumerate(photos[1:], start=2):
            inserer(connexion, "photo_post", {"post_id": identifiant, "rang": rang, "fichier": fichier})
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


def lister_photos(identifiant):
    """Les noms de fichiers des photos, dans l'ordre : la couverture, puis les suivantes."""
    return [ligne["fichier"] for ligne in get_db().execute(
        "SELECT photo AS fichier, 1 AS rang FROM post WHERE id = :id AND photo IS NOT NULL "
        "UNION ALL SELECT fichier, rang FROM photo_post WHERE post_id = :id ORDER BY rang",
        {"id": identifiant},
    )]


def photo_encore_utilisee(nom_fichier):
    return get_db().execute(
        "SELECT 1 FROM post WHERE photo = :nom "
        "UNION SELECT 1 FROM photo_post WHERE fichier = :nom", {"nom": nom_fichier}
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


def est_visible(identifiant, lectrice_id):
    return get_db().execute(
        "SELECT 1 FROM post JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
        f"WHERE post.id = :id AND {POST_AUTORISE}", {"id": identifiant, "moi": lectrice_id}
    ).fetchone() is not None


def changer_visibilite(identifiant, auteur_id, visibilite):
    """Sans effet sur ce qui reste toujours public (voir modeles/visibilite.py)."""
    connexion = get_db()
    curseur = connexion.execute(
        "UPDATE post SET visibilite = ? "
        "WHERE id = ? AND auteur_id = ? AND type = 'classique' AND anonyme = 0 "
        "AND auteur_id NOT IN (SELECT id FROM utilisatrice WHERE officielle = 1)",
        (visibilite, identifiant, auteur_id),
    )
    connexion.commit()
    return curseur.rowcount > 0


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
