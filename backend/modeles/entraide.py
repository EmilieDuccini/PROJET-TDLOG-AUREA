"""L'entraide met deux filles en contact, sans messagerie.

Celle qui aide laisse un mot et un contact. Quand la demandeuse dit « Oui, merci ! »
(aide.acceptee), elle donne le sien à son tour (aide.reponse_type et reponse_valeur).
Une demande de la roue est pressée : le oui est donné d'avance, avec le contact choisi en demandant.
"""
from db import get_db
from modeles import post

BESOINS = {
    "protection": {
        "libelle": "Tampon, serviette", "icone": "droplet",
        "info": "Beaucoup d'écoles ont aussi un distributeur gratuit : regarde près de l'infirmerie.",
    },
    "preservatif": {
        "libelle": "Préservatif", "icone": "shield-check",
        "info": "En cas d'accident, la contraception d'urgence est délivrée sans ordonnance en pharmacie. Plus elle est prise tôt, mieux elle marche.",
    },
    "douleur": {
        "libelle": "Anti-douleur", "icone": "pill",
        "info": "Vérifie la boîte, la dose et tes allergies avant de prendre un médicament.",
    },
    "rentrer": {
        "libelle": "Rentrer à deux", "icone": "walk",
        "info": "Donne-toi rendez-vous dans un lieu public et éclairé. En danger : appelle le 17, ou écris au 114 par SMS.",
    },
    "rechange": {
        "libelle": "Rechange, collant", "icone": "hanger",
        "info": "Tu pourras donner ta taille à la personne qui te répond.",
    },
    "couture": {
        "libelle": "Épingle, élastique", "icone": "needle-thread",
        "info": "Fermeture cassée, bouton perdu, cheveux dans les yeux : ça sert à ça.",
    },
    "chargeur": {
        "libelle": "Chargeur", "icone": "battery-charging",
        "info": "Tu pourras dire USB-C ou Lightning à la personne qui te répond.",
    },
    "ecoute": {
        "libelle": "Parler un peu", "icone": "ear",
        "info": "Gratuit et 24 h/24 : le 3919 pour les violences faites aux femmes, le 3114 en cas d'idées noires.",
    },
}


def lister_urgences(lectrice_id, limite=30):
    return get_db().execute(
        post.SELECTION
        + "WHERE entraide.besoin IS NOT NULL AND entraide.resolue = 0 "
        "AND post.date_creation >= datetime('now', '-1 day') "
        "ORDER BY post.id DESC LIMIT :limite",
        {"moi": lectrice_id, "limite": limite},
    ).fetchall()


def trouver_a_aider(lectrice_id):
    """La demande à montrer sur l'accueil : une urgence d'abord, sinon la plus récente."""
    return get_db().execute(
        post.SELECTION
        + "WHERE post.type = 'entraide' AND entraide.resolue = 0 AND post.auteur_id <> :moi "
        "AND (entraide.besoin IS NULL OR post.date_creation >= datetime('now', '-1 day')) "
        "AND (entraide.date_besoin IS NULL OR entraide.date_besoin >= date('now', 'localtime')) "
        "AND NOT EXISTS (SELECT 1 FROM aide WHERE aide.post_id = post.id AND aide.aidante_id = :moi) "
        "AND " + post.VISIBLE + "ORDER BY entraide.besoin IS NULL, post.id DESC LIMIT 1",
        {"moi": lectrice_id},
    ).fetchone()


def est_expiree(post_id):
    return get_db().execute(
        "SELECT 1 FROM post JOIN entraide ON entraide.post_id = post.id "
        "WHERE post.id = ? AND entraide.besoin IS NOT NULL "
        "AND post.date_creation < datetime('now', '-1 day')",
        (post_id,),
    ).fetchone() is not None


def aider(post_id, aidante_id, message, contact=None):
    """contact : (type, valeur), montré seulement à la demandeuse."""
    type_contact, valeur = contact or (None, None)
    connexion = get_db()
    connexion.execute(
        "INSERT INTO aide (post_id, aidante_id, message, contact_type, contact_valeur, "
        "acceptee, reponse_type, reponse_valeur) "
        "SELECT post_id, :aidante, :message, :type, :valeur, "
        "besoin IS NOT NULL, contact_type, contact_valeur FROM entraide WHERE post_id = :post "
        "ON CONFLICT (post_id, aidante_id) DO UPDATE SET message = excluded.message, "
        "contact_type = excluded.contact_type, contact_valeur = excluded.contact_valeur, vue = 0",
        {"post": post_id, "aidante": aidante_id, "message": message,
         "type": type_contact, "valeur": valeur},
    )
    connexion.commit()


def accepter(post_id, aide_id, contact):
    """« Oui, merci ! » : l'aidante est prévenue et reçoit le contact de la demandeuse."""
    connexion = get_db()
    curseur = connexion.execute(
        "UPDATE aide SET acceptee = 1, reponse_type = ?, reponse_valeur = ?, vue_aidante = 0 "
        "WHERE id = ? AND post_id = ? AND acceptee = 0",
        (*contact, aide_id, post_id),
    )
    connexion.commit()
    return curseur.rowcount > 0


def retirer(post_id, aidante_id):
    """Reprendre sa proposition, et le contact donné avec, tant qu'elle n'est pas acceptée."""
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM aide WHERE post_id = ? AND aidante_id = ? AND acceptee = 0",
        (post_id, aidante_id),
    )
    connexion.commit()
    return curseur.rowcount > 0


def resoudre(post_id):
    """Prévient toutes celles qui avaient proposé, et efface les contacts donnés pour rien."""
    connexion = get_db()
    with connexion:
        if connexion.execute(
            "UPDATE entraide SET resolue = 1 WHERE post_id = ? AND resolue = 0", (post_id,)
        ).rowcount:
            connexion.execute("UPDATE aide SET vue_aidante = 0 WHERE post_id = ?", (post_id,))
            connexion.execute(
                "UPDATE aide SET contact_type = NULL, contact_valeur = NULL "
                "WHERE post_id = ? AND acceptee = 0",
                (post_id,),
            )


def lister_aides(post_id):
    """Les aides reçues pour une demande, avec le nom de chaque aidante."""
    return get_db().execute(
        "SELECT aide.*, utilisatrice.nom AS auteur_nom, utilisatrice.photo AS auteur_photo "
        "FROM aide JOIN utilisatrice ON utilisatrice.id = aide.aidante_id "
        "WHERE aide.post_id = ? ORDER BY aide.id",
        (post_id,),
    ).fetchall()


SELECTION_AIDE = """
    SELECT aide.*, entraide.titre, entraide.lieu, entraide.date_besoin, entraide.besoin, entraide.resolue,
        post.anonyme, post.auteur_id, utilisatrice.nom AS auteur_nom, utilisatrice.photo AS auteur_photo,
        utilisatrice.ecole AS auteur_ecole, utilisatrice.promo AS auteur_promo
    FROM aide
    JOIN entraide ON entraide.post_id = aide.post_id
    JOIN post ON post.id = aide.post_id
    JOIN utilisatrice ON utilisatrice.id = post.auteur_id
"""


def mes_aides(utilisatrice_id):
    """Les aides que j'ai proposées, et l'autrice de chaque demande. Les « oui » d'abord.

    Si la demande est anonyme, c'est à l'appelant de taire l'autrice tant qu'elle n'a pas dit oui.
    """
    return get_db().execute(
        SELECTION_AIDE + "WHERE aide.aidante_id = ? "
        "ORDER BY entraide.resolue, aide.acceptee DESC, aide.id DESC LIMIT 30",
        (utilisatrice_id,),
    ).fetchall()


def trouver_mon_aide(post_id, utilisatrice_id):
    return get_db().execute(
        SELECTION_AIDE + "WHERE aide.post_id = ? AND aide.aidante_id = ?", (post_id, utilisatrice_id)
    ).fetchone()


def mes_demandes(utilisatrice_id):
    """Mes demandes, celles à régler d'abord. Une urgence passée sans réponse n'intéresse plus personne."""
    return get_db().execute(
        post.SELECTION
        + "WHERE post.type = 'entraide' AND post.auteur_id = :moi "
        "AND (entraide.besoin IS NULL OR post.date_creation >= datetime('now', '-1 day') "
        "OR EXISTS (SELECT 1 FROM aide WHERE aide.post_id = post.id)) "
        "ORDER BY entraide.resolue, post.id DESC LIMIT 30",
        {"moi": utilisatrice_id},
    ).fetchall()


def compter_nouvelles(utilisatrice_id):
    """Les réponses à mes demandes et les « oui » à mes aides que je n'ai pas encore vus."""
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM aide JOIN post ON post.id = aide.post_id "
        "JOIN entraide ON entraide.post_id = post.id "
        "WHERE entraide.resolue = 0 AND ((post.auteur_id = :moi AND aide.vue = 0) "
        "OR (aide.aidante_id = :moi AND aide.acceptee = 1 AND aide.vue_aidante = 0))",
        {"moi": utilisatrice_id},
    ).fetchone()["n"]


def marquer_vues(utilisatrice_id):
    connexion = get_db()
    with connexion:
        connexion.execute(
            "UPDATE aide SET vue = 1 WHERE post_id IN (SELECT id FROM post WHERE auteur_id = ?)",
            (utilisatrice_id,),
        )
        connexion.execute("UPDATE aide SET vue_aidante = 1 WHERE aidante_id = ?", (utilisatrice_id,))
