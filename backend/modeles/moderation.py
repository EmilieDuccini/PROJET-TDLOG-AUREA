from db import get_db

MOTIFS = {
    "inapproprie": "Contenu inapproprié",
    "harcelement": "Harcèlement ou propos blessants",
    "faux_profil": "Faux profil ou usurpation",
    "spam": "Spam ou publicité",
    "autre": "Autre raison",
}


def signaler(post_id, signaleuse_id, motif):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO signalement (post_id, signaleuse_id, motif) VALUES (?, ?, ?) "
        "ON CONFLICT (post_id, signaleuse_id) DO UPDATE SET motif = excluded.motif",
        (post_id, signaleuse_id, motif),
    )
    connexion.commit()


def mettre_en_sourdine(utilisatrice_id, masquee_id):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO sourdine (utilisatrice_id, masquee_id) VALUES (?, ?) "
        "ON CONFLICT (utilisatrice_id, masquee_id) DO NOTHING",
        (utilisatrice_id, masquee_id),
    )
    connexion.commit()


def retirer_sourdine(utilisatrice_id, masquee_id):
    connexion = get_db()
    connexion.execute(
        "DELETE FROM sourdine WHERE utilisatrice_id = ? AND masquee_id = ?",
        (utilisatrice_id, masquee_id),
    )
    connexion.commit()


def est_en_sourdine(utilisatrice_id, masquee_id):
    return get_db().execute(
        "SELECT 1 FROM sourdine WHERE utilisatrice_id = ? AND masquee_id = ?",
        (utilisatrice_id, masquee_id),
    ).fetchone() is not None


def lister_sourdines(utilisatrice_id):
    """Celles que j'ai mises en sourdine, la plus récente d'abord."""
    return get_db().execute(
        "SELECT utilisatrice.id, utilisatrice.nom, utilisatrice.ecole, utilisatrice.promo, "
        "utilisatrice.photo FROM sourdine "
        "JOIN utilisatrice ON utilisatrice.id = sourdine.masquee_id "
        "WHERE sourdine.utilisatrice_id = ? "
        "ORDER BY sourdine.date_creation DESC, utilisatrice.nom",
        (utilisatrice_id,),
    ).fetchall()
