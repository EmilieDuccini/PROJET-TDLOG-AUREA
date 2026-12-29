from db import get_db

DELAI_JOURS = 3

STATUT = (
    "CASE WHEN demande.statut = 'en_attente' AND "
    f"demande.date_creation < datetime('now', '-{DELAI_JOURS} days') "
    "THEN 'expiree' ELSE demande.statut END"
)

SELECTION = (
    "SELECT demande.id, demande.vetement_id, demande.demandeuse_id, demande.date_souhaitee, "
    f"demande.message, demande.date_creation, {STATUT} AS statut, "
    "demande.vue_proprietaire, demande.vue_demandeuse, "
    f"datetime(demande.date_creation, '+{DELAI_JOURS} days') AS date_limite, "
    "vetement.titre, vetement.categorie, vetement.photo, vetement.mode, vetement.proprietaire_id, "
    "demandeuse.nom AS demandeuse_nom, demandeuse.email AS demandeuse_email, "
    "demandeuse.photo AS demandeuse_photo, proprietaire.photo AS proprietaire_photo, "
    "proprietaire.nom AS proprietaire_nom, proprietaire.email AS proprietaire_email "
    "FROM demande JOIN vetement ON vetement.id = demande.vetement_id "
    "JOIN utilisatrice AS demandeuse ON demandeuse.id = demande.demandeuse_id "
    "JOIN utilisatrice AS proprietaire ON proprietaire.id = vetement.proprietaire_id "
)


def trouver(identifiant):
    return get_db().execute(SELECTION + "WHERE demande.id = ?", (identifiant,)).fetchone()


def recues(utilisatrice_id):
    return get_db().execute(
        SELECTION + "WHERE vetement.proprietaire_id = ? ORDER BY demande.id DESC LIMIT 100",
        (utilisatrice_id,),
    ).fetchall()


def envoyees(utilisatrice_id):
    return get_db().execute(
        SELECTION + "WHERE demande.demandeuse_id = ? ORDER BY demande.id DESC LIMIT 100",
        (utilisatrice_id,),
    ).fetchall()


def en_cours(vetement_id, demandeuse_id):
    return get_db().execute(
        SELECTION + f"WHERE demande.vetement_id = ? AND demande.demandeuse_id = ? "
        f"AND {STATUT} IN ('en_attente', 'acceptee') ORDER BY demande.id DESC",
        (vetement_id, demandeuse_id),
    ).fetchone()


def emprunter(vetement_id, demandeuse_id, date_souhaitee, message):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO demande (vetement_id, demandeuse_id, date_souhaitee, message) "
        "VALUES (?, ?, ?, ?)",
        (vetement_id, demandeuse_id, date_souhaitee, message),
    )
    connexion.commit()


def bloquer(connexion, vetement_id):
    return connexion.execute(
        "UPDATE vetement SET disponible = 0 WHERE id = ? AND disponible = 1", (vetement_id,)
    ).rowcount > 0


def shotgun(vetement_id, demandeuse_id):
    connexion = get_db()
    with connexion:
        if not bloquer(connexion, vetement_id):
            return False
        connexion.execute(
            "INSERT INTO demande (vetement_id, demandeuse_id, statut) VALUES (?, ?, 'acceptee')",
            (vetement_id, demandeuse_id),
        )
    return True


def accepter(identifiant, vetement_id):
    connexion = get_db()
    with connexion:
        if not bloquer(connexion, vetement_id):
            return False
        connexion.execute(
            "UPDATE demande SET statut = 'acceptee', vue_demandeuse = 0 WHERE id = ?",
            (identifiant,),
        )
    return True


def refuser(identifiant):
    connexion = get_db()
    connexion.execute(
        "UPDATE demande SET statut = 'refusee', vue_demandeuse = 0 WHERE id = ?", (identifiant,)
    )
    connexion.commit()


def annuler(identifiant, vetement_id, etait_acceptee):
    connexion = get_db()
    with connexion:
        connexion.execute(
            "UPDATE demande SET statut = 'annulee', vue_proprietaire = 0 WHERE id = ?",
            (identifiant,),
        )
        if etait_acceptee:
            connexion.execute("UPDATE vetement SET disponible = 1 WHERE id = ?", (vetement_id,))


def remettre_en_vitrine(vetement_id):
    connexion = get_db()
    with connexion:
        connexion.execute(
            "UPDATE demande SET statut = 'terminee', vue_demandeuse = 0 "
            "WHERE vetement_id = ? AND statut = 'acceptee'",
            (vetement_id,),
        )
        connexion.execute("UPDATE vetement SET disponible = 1 WHERE id = ?", (vetement_id,))


def compter_nouvelles(utilisatrice_id):
    return get_db().execute(
        "SELECT COUNT(*) AS n FROM demande JOIN vetement ON vetement.id = demande.vetement_id "
        "WHERE (vetement.proprietaire_id = :moi AND demande.vue_proprietaire = 0) "
        "OR (demande.demandeuse_id = :moi AND demande.vue_demandeuse = 0)",
        {"moi": utilisatrice_id},
    ).fetchone()["n"]


def attend_quelque_chose(utilisatrice_id):
    """Vrai si une demande non vue mérite d'allumer la cloche. Un refus ou une annulation, non."""
    return get_db().execute(
        "SELECT 1 FROM demande JOIN vetement ON vetement.id = demande.vetement_id "
        "WHERE (vetement.proprietaire_id = :moi AND demande.vue_proprietaire = 0 "
        f"AND {STATUT} IN ('en_attente', 'acceptee')) "
        f"OR (demande.demandeuse_id = :moi AND demande.vue_demandeuse = 0 AND {STATUT} = 'acceptee') "
        "LIMIT 1",
        {"moi": utilisatrice_id},
    ).fetchone() is not None


def marquer_vues(utilisatrice_id):
    connexion = get_db()
    with connexion:
        connexion.execute(
            "UPDATE demande SET vue_proprietaire = 1 WHERE vetement_id IN "
            "(SELECT id FROM vetement WHERE proprietaire_id = ?)",
            (utilisatrice_id,),
        )
        connexion.execute(
            "UPDATE demande SET vue_demandeuse = 1 WHERE demandeuse_id = ?", (utilisatrice_id,)
        )
