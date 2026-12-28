from db import get_db, simplifier
from modeles import post

MOTS_VIDES = {"de", "du", "des", "la", "le", "les", "un", "une", "et", "en", "au", "aux", "pour", "a", "d", "l"}


def decouper(texte):
    propre = "".join(lettre if lettre.isalnum() else " " for lettre in simplifier(texte))
    mots = propre.split()[:8]
    utiles = [mot for mot in mots if mot not in MOTS_VIDES] or mots
    return [mot[:-1] if len(mot) > 3 and mot[-1] in "sx" else mot for mot in utiles]


def condition(expression, mots, parametres):
    morceaux = []
    for rang, mot in enumerate(mots):
        parametres[f"mot{rang}"] = mot
        morceaux.append(f"instr(simplifier({expression}), :mot{rang}) > 0")
    return " AND ".join(morceaux)


def profils(mots, limite):
    parametres = {"limite": limite}
    filtre = condition("nom || ' ' || ecole", mots, parametres)
    return get_db().execute(
        f"SELECT id, nom, ecole, promo, photo FROM utilisatrice WHERE {filtre} "
        "ORDER BY nom LIMIT :limite",
        parametres,
    ).fetchall()


def publications(lectrice_id, mots, type_post, limite):
    parametres = {"moi": lectrice_id, "type": type_post, "limite": limite}
    texte = (
        "post.contenu || ' ' || COALESCE(evenement.titre, entraide.titre, '') || ' ' || "
        "COALESCE(evenement.lieu, entraide.lieu, '') || ' ' || COALESCE(evenement.organisateur, '') "
        "|| ' ' || CASE post.anonyme WHEN 1 THEN '' ELSE utilisatrice.nom END"
    )
    filtre = condition(texte, mots, parametres)
    return get_db().execute(
        post.SELECTION
        + f"WHERE post.type = :type AND entraide.besoin IS NULL AND {post.VISIBLE} AND {filtre} "
        "ORDER BY post.id DESC LIMIT :limite",
        parametres,
    ).fetchall()
