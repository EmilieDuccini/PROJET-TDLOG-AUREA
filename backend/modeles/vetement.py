from db import get_db, simplifier
from modeles.recherche import condition, decouper

CATEGORIES = {
    "chapeau": "Chapeaux",
    "sac": "Sacs",
    "accessoire": "Bijoux et accessoires",
    "chemise": "Chemises",
    "tshirt": "T-shirts",
    "pull": "Pulls",
    "veste": "Vestes de tailleur",
    "manteau": "Manteaux",
    "robe": "Robes",
    "robe_gala": "Robes de gala",
    "jupe": "Jupes",
    "pantalon": "Pantalons",
    "costume": "Pantalons de costume",
    "chaussures": "Chaussures",
    "sport": "Ski et sport",
}
TAILLES = ["XS", "S", "M", "L", "XL", "XXL", "35", "36", "37", "38", "39", "40", "41", "42", "Unique"]
MODES = {"pret": "Prêt", "don": "Don"}

SELECTION = (
    "SELECT vetement.*, utilisatrice.nom AS proprietaire_nom, "
    "utilisatrice.ecole AS proprietaire_ecole, utilisatrice.photo AS proprietaire_photo "
    "FROM vetement JOIN utilisatrice ON utilisatrice.id = vetement.proprietaire_id "
)


def lister(lectrice_id, avant_id=None, limite=12, recherche="", categorie=None,
           taille=None, mode=None, lieu="", proprietaire_id=None):
    parametres = {
        "moi": lectrice_id, "avant": avant_id, "limite": limite, "categorie": categorie,
        "taille": taille, "mode": mode, "proprietaire": proprietaire_id,
        "lieu": simplifier(lieu).strip(),
    }
    filtres = []
    if proprietaire_id is None:
        filtres.append(
            "vetement.proprietaire_id NOT IN "
            "(SELECT masquee_id FROM sourdine WHERE utilisatrice_id = :moi)"
        )
    else:
        filtres.append("vetement.proprietaire_id = :proprietaire")
    if avant_id is not None:
        filtres.append("vetement.id < :avant")
    if categorie:
        filtres.append("vetement.categorie = :categorie")
    if taille:
        filtres.append("vetement.taille = :taille")
    if mode:
        filtres.append("vetement.mode = :mode")
    if parametres["lieu"]:
        filtres.append("instr(simplifier(vetement.lieu), :lieu) > 0")
    mots = decouper(recherche)
    if mots:
        libelles = " ".join(
            f"WHEN '{code}' THEN '{libelle}'" for code, libelle in CATEGORIES.items()
        )
        filtres.append(condition(
            "vetement.titre || ' ' || COALESCE(vetement.description, '') || ' ' || vetement.lieu "
            f"|| ' ' || CASE vetement.categorie {libelles} ELSE '' END",
            mots, parametres,
        ))
    return get_db().execute(
        SELECTION + "WHERE " + " AND ".join(filtres) + " ORDER BY vetement.id DESC LIMIT :limite",
        parametres,
    ).fetchall()


def trouver(identifiant):
    return get_db().execute(
        SELECTION + "WHERE vetement.id = ?", (identifiant,)
    ).fetchone()


def creer(proprietaire_id, titre, categorie, taille, lieu, mode, description=None, photo=None):
    connexion = get_db()
    curseur = connexion.execute(
        "INSERT INTO vetement (proprietaire_id, titre, description, categorie, taille, lieu, mode, photo) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (proprietaire_id, titre, description, categorie, taille, lieu, mode, photo),
    )
    connexion.commit()
    return curseur.lastrowid


def supprimer(identifiant, proprietaire_id):
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM vetement WHERE id = ? AND proprietaire_id = ?",
        (identifiant, proprietaire_id),
    )
    connexion.commit()
    return curseur.rowcount > 0


def compter_par_categorie():
    lignes = get_db().execute(
        "SELECT categorie, COUNT(*) AS n FROM vetement GROUP BY categorie"
    ).fetchall()
    return {ligne["categorie"]: ligne["n"] for ligne in lignes}
