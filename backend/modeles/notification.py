"""Ce qui s'est passé récemment sur mes publications et mes commentaires, pour le menu de la cloche.

Le reste de la cloche (amies, entraide, garde-robe, sorties) vient des autres modèles.
"""
from db import get_db
from modeles import post

DELAI = "'-7 days'"


def compter_aimes(moi, limite=3):
    """Par publication, le nombre de j'aime des 7 derniers jours. Jamais les noms : le site ne les dit nulle part."""
    return get_db().execute(
        "SELECT post.id, post.contenu, COALESCE(evenement.titre, entraide.titre) AS titre, "
        "COUNT(*) AS n, MAX(aime.date_creation) AS quand "
        "FROM aime JOIN post ON post.id = aime.post_id "
        "LEFT JOIN evenement ON evenement.post_id = post.id "
        "LEFT JOIN entraide ON entraide.post_id = post.id "
        "WHERE post.auteur_id = :moi AND aime.utilisatrice_id <> :moi "
        f"AND aime.date_creation >= datetime('now', {DELAI}) "
        "GROUP BY post.id ORDER BY quand DESC LIMIT :limite",
        {"moi": moi, "limite": limite},
    ).fetchall()


def lister_reponses(moi):
    """Une ligne par publication et par personne qui m'a répondu depuis 7 jours, la dernière d'abord.

    Un commentaire s'adresse à l'autrice de la publication ; une réponse, à la personne
    citée avec le « @ », ou sinon à celle du commentaire sous lequel elle est rangée.
    chez_moi : la réponse est sous une de mes publications.
    """
    return get_db().execute(
        "SELECT post.id, post.contenu, COALESCE(evenement.titre, entraide.titre) AS titre, "
        "post.auteur_id = :moi AS chez_moi, "
        "(post.anonyme = 1 AND post.auteur_id = commentaire.auteur_id) AS autrice_anonyme, "
        "autrice.nom, autrice.photo, MAX(commentaire.id) AS commentaire_id "
        "FROM commentaire JOIN post ON post.id = commentaire.post_id "
        "JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
        "JOIN utilisatrice AS autrice ON autrice.id = commentaire.auteur_id "
        "LEFT JOIN commentaire AS parent ON parent.id = commentaire.parent_id "
        "LEFT JOIN evenement ON evenement.post_id = post.id "
        "LEFT JOIN entraide ON entraide.post_id = post.id "
        "WHERE COALESCE(commentaire.reponse_a_id, parent.auteur_id, post.auteur_id) = :moi "
        f"AND commentaire.auteur_id <> :moi AND {post.VISIBLE} "
        # Taire une autrice anonyme dirait qui elle est : la sourdine ne la concerne pas.
        "AND (autrice_anonyme OR commentaire.auteur_id NOT IN "
        "(SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi)) "
        f"AND commentaire.date_creation >= datetime('now', {DELAI}) "
        "GROUP BY post.id, autrice.id ORDER BY commentaire_id DESC",
        {"moi": moi},
    ).fetchall()
