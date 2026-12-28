from db import get_db, simplifier
from modeles.catalogue import QUESTIONS, choix_de


def cle_de(nom):
    return " ".join(simplifier(nom).split())


def charger_catalogue(connexion):
    connexion.executemany(
        "INSERT INTO interet (categorie, nom, cle, propose) VALUES (?, ?, ?, 1) "
        "ON CONFLICT (categorie, cle) DO UPDATE SET nom = excluded.nom, propose = 1 "
        "WHERE interet.propose = 0",
        [(categorie, nom, cle_de(nom)) for categorie in QUESTIONS for nom in choix_de(categorie)],
    )


def lister_choix():
    choix = {categorie: [] for categorie in QUESTIONS}
    for ligne in get_db().execute("SELECT categorie, nom FROM interet WHERE propose = 1 ORDER BY id"):
        if ligne["categorie"] in choix:
            choix[ligne["categorie"]].append(ligne["nom"])
    return choix


def questions_vues(utilisatrice_id):
    lignes = get_db().execute(
        "SELECT categorie, importance FROM question_vue WHERE utilisatrice_id = ?", (utilisatrice_id,)
    ).fetchall()
    return {ligne["categorie"]: ligne["importance"] for ligne in lignes}


def lister_gouts(utilisatrice_id, lectrice_id=None):
    gouts = {categorie: [] for categorie in QUESTIONS}
    lignes = get_db().execute(
        "SELECT interet.categorie, interet.nom, interet.propose, "
        "EXISTS (SELECT 1 FROM gout AS mien WHERE mien.interet_id = interet.id "
        "AND mien.utilisatrice_id = ?) AS commun "
        "FROM gout JOIN interet ON interet.id = gout.interet_id "
        "WHERE gout.utilisatrice_id = ? ORDER BY interet.propose DESC, interet.id",
        (lectrice_id, utilisatrice_id),
    ).fetchall()
    for ligne in lignes:
        if ligne["categorie"] in gouts:
            gouts[ligne["categorie"]].append(ligne)
    return gouts


def repondre(utilisatrice_id, categorie, choix, libres, importance):
    connexion = get_db()
    with connexion:
        connexion.execute(
            "DELETE FROM gout WHERE utilisatrice_id = ? AND interet_id IN "
            "(SELECT id FROM interet WHERE categorie = ?)",
            (utilisatrice_id, categorie),
        )
        for nom in libres:
            connexion.execute(
                "INSERT INTO interet (categorie, nom, cle) VALUES (?, ?, ?) "
                "ON CONFLICT (categorie, cle) DO NOTHING",
                (categorie, nom, cle_de(nom)),
            )
        connexion.executemany(
            "INSERT INTO gout (utilisatrice_id, interet_id) "
            "SELECT ?, id FROM interet WHERE categorie = ? AND cle = ? "
            "ON CONFLICT DO NOTHING",
            [(utilisatrice_id, categorie, cle_de(nom)) for nom in [*choix, *libres]],
        )
        connexion.execute(
            "INSERT INTO question_vue (utilisatrice_id, categorie, importance) VALUES (?, ?, ?) "
            "ON CONFLICT (utilisatrice_id, categorie) DO UPDATE SET importance = excluded.importance",
            (utilisatrice_id, categorie, importance),
        )
        connexion.execute(
            "DELETE FROM interet WHERE propose = 0 AND categorie = ? "
            "AND id NOT IN (SELECT interet_id FROM gout)",
            (categorie,),
        )


def tout_passer(utilisatrice_id):
    connexion = get_db()
    with connexion:
        connexion.executemany(
            "INSERT INTO question_vue (utilisatrice_id, categorie) VALUES (?, ?) ON CONFLICT DO NOTHING",
            [(utilisatrice_id, categorie) for categorie in QUESTIONS],
        )
