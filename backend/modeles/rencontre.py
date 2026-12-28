"""Algorithme de rencontre : classe les autres utilisatrices selon les goûts partagés.

Chaque goût en commun rapporte : rareté x importance.
- rareté : 1 point si tout le monde a ce goût, puis 1 de plus à chaque fois
  que la part de personnes qui l'ont est divisée par deux ;
- importance : moyenne des deux notes sur 10 données au thème, divisée par 5
  (une note absente compte comme 5, ce qui ne change rien au score).
Le score d'un profil est la somme de ces points.

Tout le monde peut apparaître, même sans goût en commun : ces profils passent à la fin.
Celles qui ont déjà proposé de devenir amies passent en premier. On ne repropose pas
un profil déjà choisi ou passé.
"""
from math import log2

from db import get_db

IMPORTANCE_NEUTRE = 5

# Ces deux réponses ne vont pas avec elles-mêmes, mais l'une avec l'autre.
COMPLEMENTS = {
    "trouver une mentor": ("etre mentor", "Peut être ta mentor"),
    "etre mentor": ("trouver une mentor", "Cherche une mentor"),
}


def calculer_points(nb_reponses, nb_avec_ce_gout, mon_importance, son_importance):
    rarete = 1 + log2(nb_reponses / nb_avec_ce_gout)
    mienne = mon_importance or IMPORTANCE_NEUTRE
    sienne = son_importance or IMPORTANCE_NEUTRE
    return rarete * (mienne + sienne) / (2 * IMPORTANCE_NEUTRE)


def gouts_recherches(utilisatrice_id):
    """Les goûts à chercher chez les autres : {identifiant du goût: texte à afficher}."""
    connexion = get_db()
    recherches = {}
    for ligne in connexion.execute(
        "SELECT interet.id, interet.categorie, interet.cle, interet.nom "
        "FROM gout JOIN interet ON interet.id = gout.interet_id WHERE gout.utilisatrice_id = ?",
        (utilisatrice_id,),
    ).fetchall():
        if ligne["categorie"] == "recherche" and ligne["cle"] in COMPLEMENTS:
            cle, texte = COMPLEMENTS[ligne["cle"]]
            oppose = connexion.execute(
                "SELECT id FROM interet WHERE categorie = 'recherche' AND cle = ?", (cle,)
            ).fetchone()
            if oppose is not None:
                recherches[oppose["id"]] = texte
        else:
            recherches[ligne["id"]] = ligne["nom"]
    return recherches


def lister_candidates(utilisatrice_id):
    return get_db().execute(
        "SELECT autre.id, autre.nom, autre.ecole, autre.promo, autre.photo, autre.description, "
        "EXISTS (SELECT 1 FROM rencontre WHERE auteur_id = autre.id AND cible_id = :moi "
        "AND choix = 'amie') AS a_demande, "
        "(SELECT COUNT(*) FROM photo_profil WHERE utilisatrice_id = autre.id) AS nb_photos "
        "FROM utilisatrice AS autre "
        "WHERE autre.id <> :moi AND autre.officielle = 0 "
        "AND NOT EXISTS (SELECT 1 FROM rencontre WHERE auteur_id = :moi AND cible_id = autre.id) "
        "AND NOT EXISTS (SELECT 1 FROM sourdine "
        "WHERE (utilisatrice_id = :moi AND masquee_id = autre.id) "
        "OR (utilisatrice_id = autre.id AND masquee_id = :moi))",
        {"moi": utilisatrice_id},
    ).fetchall()


def lister_gouts_communs(utilisatrice_id, recherches):
    if not recherches:
        return []
    trous = ", ".join("?" for _ in recherches)
    return get_db().execute(
        "SELECT gout.utilisatrice_id, gout.interet_id, "
        "mienne.importance AS mon_importance, sienne.importance AS son_importance, "
        "(SELECT COUNT(*) FROM gout AS tous WHERE tous.interet_id = gout.interet_id) AS nb_avec_ce_gout "
        "FROM gout "
        "JOIN interet ON interet.id = gout.interet_id "
        "LEFT JOIN question_vue AS mienne ON mienne.categorie = interet.categorie "
        "AND mienne.utilisatrice_id = ? "
        "LEFT JOIN question_vue AS sienne ON sienne.categorie = interet.categorie "
        "AND sienne.utilisatrice_id = gout.utilisatrice_id "
        f"WHERE gout.interet_id IN ({trous})",
        (utilisatrice_id, *recherches),
    ).fetchall()


def proposer(utilisatrice_id, limite=20):
    """La pile de profils, dans l'ordre où on les découvre."""
    profils = {
        ligne["id"]: {"compte": ligne, "score": 0, "communs": []}
        for ligne in lister_candidates(utilisatrice_id)
    }
    recherches = gouts_recherches(utilisatrice_id)
    nb_reponses = get_db().execute(
        "SELECT COUNT(DISTINCT utilisatrice_id) AS n FROM gout"
    ).fetchone()["n"]
    for ligne in lister_gouts_communs(utilisatrice_id, recherches):
        profil = profils.get(ligne["utilisatrice_id"])
        if profil is None:
            continue
        points = calculer_points(
            nb_reponses, ligne["nb_avec_ce_gout"], ligne["mon_importance"], ligne["son_importance"]
        )
        profil["score"] += points
        profil["communs"].append((points, recherches[ligne["interet_id"]]))
    for profil in profils.values():
        profil["communs"] = [nom for _, nom in sorted(profil["communs"], key=lambda c: (-c[0], c[1]))]
    return sorted(profils.values(), key=lambda p: (
        -p["compte"]["a_demande"], -p["score"], -p["compte"]["nb_photos"], p["compte"]["id"]
    ))[:limite]
