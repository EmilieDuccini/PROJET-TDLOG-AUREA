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


def est_expiree(post_id):
    return get_db().execute(
        "SELECT 1 FROM post JOIN entraide ON entraide.post_id = post.id "
        "WHERE post.id = ? AND entraide.besoin IS NOT NULL "
        "AND post.date_creation < datetime('now', '-1 day')",
        (post_id,),
    ).fetchone() is not None


def aider(post_id, aidante_id, message):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO aide (post_id, aidante_id, message) VALUES (?, ?, ?) "
        "ON CONFLICT (post_id, aidante_id) DO UPDATE SET message = excluded.message, vue = 0",
        (post_id, aidante_id, message),
    )
    connexion.commit()


def lister_aides(post_id):
    return get_db().execute(
        "SELECT aide.id, aide.aidante_id AS auteur_id, aide.message, aide.date_creation, "
        "utilisatrice.nom AS auteur_nom, utilisatrice.photo AS auteur_photo "
        "FROM aide JOIN utilisatrice ON utilisatrice.id = aide.aidante_id "
        "WHERE aide.post_id = ? ORDER BY aide.id",
        (post_id,),
    ).fetchall()


def marquer_vues(post_id):
    connexion = get_db()
    connexion.execute("UPDATE aide SET vue = 1 WHERE post_id = ?", (post_id,))
    connexion.commit()


def resoudre(post_id):
    connexion = get_db()
    connexion.execute("UPDATE entraide SET resolue = 1 WHERE post_id = ?", (post_id,))
    connexion.commit()


def compter_nouvelles(utilisatrice_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM aide JOIN post ON post.id = aide.post_id "
        "JOIN entraide ON entraide.post_id = post.id "
        "WHERE post.auteur_id = ? AND aide.vue = 0 AND entraide.resolue = 0",
        (utilisatrice_id,),
    ).fetchone()["n"]


def mes_demandes(utilisatrice_id):
    return get_db().execute(
        post.SELECTION
        + "WHERE post.type = 'entraide' AND post.auteur_id = :moi AND entraide.resolue = 0 "
        "AND (SELECT COUNT(*) FROM aide WHERE aide.post_id = post.id) > 0 "
        "ORDER BY post.id DESC LIMIT 20",
        {"moi": utilisatrice_id},
    ).fetchall()
