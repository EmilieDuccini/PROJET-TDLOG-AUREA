"""Qui peut voir quoi. Toutes les requêtes du site utilisent ces règles.

Une publication ou un vêtement est réservé aux amies si son autrice l'a choisi,
ou si son compte est privé. Restent toujours publics :
- les événements et l'entraide, parce que c'est là qu'on se rencontre ;
- les publications anonymes : réservées aux amies, elles diraient que l'autrice en est une ;
- les comptes officiels (écoles, associations), que personne ne peut avoir pour amies ;
- la carte de visite (nom, photos, école, description, intérêts), qui sert à Rencontres.

Ces morceaux de SQL attendent le paramètre :moi (la lectrice) et la table utilisatrice.
"""
from db import get_db

TOUTES, AMIES = "toutes", "amies"
CHOIX = (TOUTES, AMIES)


def est_amie(colonne):
    """Vrai si la personne désignée par la colonne et la lectrice se sont choisies."""
    return (
        "EXISTS (SELECT 1 FROM rencontre AS aller JOIN rencontre AS retour "
        "ON retour.auteur_id = aller.cible_id AND retour.cible_id = aller.auteur_id "
        f"WHERE aller.auteur_id = :moi AND aller.cible_id = {colonne} "
        "AND aller.choix = 'amie' AND retour.choix = 'amie')"
    )


POST_RESERVE = (
    "(post.type = 'classique' AND post.anonyme = 0 AND utilisatrice.officielle = 0 "
    "AND (post.visibilite = 'amies' OR utilisatrice.prive = 1))"
)
POST_AUTORISE = (
    f"(NOT {POST_RESERVE} OR post.auteur_id = :moi OR {est_amie('post.auteur_id')})"
)

VETEMENT_RESERVE = (
    "(utilisatrice.officielle = 0 AND (vetement.visibilite = 'amies' OR utilisatrice.prive = 1))"
)
VETEMENT_AUTORISE = (
    f"(NOT {VETEMENT_RESERVE} OR vetement.proprietaire_id = :moi "
    f"OR {est_amie('vetement.proprietaire_id')})"
)


def sont_amies(moi, autre_id):
    return get_db().execute(
        "SELECT " + est_amie(":autre") + " AS oui", {"moi": moi, "autre": autre_id}
    ).fetchone()["oui"] == 1
