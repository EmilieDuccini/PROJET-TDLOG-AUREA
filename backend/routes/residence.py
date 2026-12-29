"""Les sections de la page d'accueil : une résidence, le soir, où chaque fenêtre allumée
est une fille à rencontrer.

Chaque fonction prépare une section et ne montre que quelques éléments :
la page ne s'allonge jamais, la suite est derrière le bouton « Voir plus ».
"""
from datetime import datetime

from flask import url_for

from modeles import evenement, rencontre, utilisatrice, vetement
from modeles.entraide import BESOINS
from routes.outils import adresse_photo, initiales
from routes.rencontres import identite

FENETRES = 4
SORTIES = 3
VISAGES = 3
COMMUNS = 4
BESOINS_RAPIDES = ("protection", "rentrer", "douleur")

NOMBRES = {1: "Une fille a", 2: "Deux filles ont", 3: "Trois filles ont", 4: "Quatre filles ont"}
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc.")


def prenom(nom):
    return nom.split()[0]


def enumerer(noms, autres="autres"):
    """« Lucie », « Lucie et Elena », « Lucie, Elena et Mei », « Lucie, Elena et 6 autres »."""
    noms = list(noms)
    if len(noms) > 3:
        noms = [*noms[:2], f"{len(noms) - 2} {autres}"]
    if len(noms) < 2:
        return "".join(noms)
    return f"{', '.join(noms[:-1])} et {noms[-1]}"


def heure(quand):
    return f"{quand.hour} h {quand.minute:02d}" if quand.minute else f"{quand.hour} h"


def visage(personne):
    return {
        "nom": personne["nom"],
        "initiales": initiales(personne["nom"]),
        "photo_profil": adresse_photo(personne["photo"]),
        "profil": url_for("profil.page_profil_autre", identifiant=personne["id"]),
    }


def est_le_soir(maintenant):
    return maintenant.hour >= 18 or maintenant.hour < 5


def fenetres(moi):
    compte = utilisatrice.trouver_par_id(moi)
    filles = []
    for profil in rencontre.proposer(moi, FENETRES):
        autre = profil["compte"]
        communs = list(profil["communs"])
        if autre["ecole"] == compte["ecole"]:
            communs.append("Même école")
        if compte["promo"] and autre["promo"] == compte["promo"]:
            communs.append("Même promo")
        filles.append({
            **identite(autre),
            "description": autre["description"],
            "communs": communs[:COMMUNS],
            "a_demande": bool(autre["a_demande"]),
            "adresse": url_for("profil.page_profil_autre", identifiant=autre["id"]),
        })
    return filles


def pied_de_sortie(ligne, moi):
    """Le bas d'une sortie : qui y va, et si je viens seule, qui d'autre vient seule."""
    seule = evenement.vient_seule(ligne["id"], moi)
    personnes = (evenement.lister_seules if seule else evenement.lister_amies)(ligne["id"], moi)
    noms = enumerer(prenom(personne["nom"]) for personne in personnes)
    plusieurs = len(personnes) > 1
    if seule and personnes:
        phrase = f"{noms} {'viennent seules' if plusieurs else 'vient seule'} aussi. Retrouvez-vous à l'entrée."
    elif seule:
        phrase = "Tu es la première à venir seule. Les prochaines s'afficheront ici."
    elif personnes and ligne["officiel"]:
        phrase = f"{noms} y {'vont' if plusieurs else 'va'}"
    elif personnes:
        phrase = f"{noms} {'sont intéressées' if plusieurs else 'est intéressée'}"
    elif ligne["auteur_id"] == moi:
        phrase = "C'est toi qui proposes"
    else:
        phrase = f"Proposé par {ligne['organisateur'] or prenom(ligne['auteur_nom'])}"
    return {
        "id": ligne["id"],
        "titre": ligne["titre"],
        "avec_bouton": bool(ligne["avec_bouton"]),
        "seule": seule,
        "phrase": phrase,
        "visages": [visage(personne) for personne in personnes[:VISAGES]],
    }


def sorties(moi, maintenant):
    lignes = evenement.lister_a_venir(moi, maintenant.strftime("%Y-%m-%d %H:%M"), limite=SORTIES)
    resultat = []
    for ligne in lignes:
        quand = datetime.fromisoformat(ligne["date_evenement"])
        resultat.append({
            **pied_de_sortie(ligne, moi),
            "adresse": url_for("accueil.page_publication", identifiant=ligne["id"]),
            "jour": quand.day,
            "mois": MOIS[quand.month - 1],
            "quand": f"{JOURS[quand.weekday()].capitalize()}, {heure(quand)}",
            "lieu": ligne["lieu"],
        })
    return resultat


def tenues(moi, maintenant):
    """Trois occasions, et pour chacune le dernier vêtement proposé par une autre fille."""
    saison = (
        ("L'été", ("robe", "jupe", "tshirt")) if 4 <= maintenant.month <= 9
        else ("L'hiver", ("pull", "manteau"))
    )
    occasions = (("Le gala", ("robe_gala",)), ("L'entretien", ("veste", "costume", "chemise")), saison)
    resultat = []
    for occasion, categories in occasions:
        ligne = vetement.proposer(moi, categories)
        if ligne is not None:
            resultat.append({
                "occasion": occasion,
                "titre": ligne["titre"],
                "categorie": ligne["categorie"],
                "photo": adresse_photo(ligne["photo"]),
                "mode": ligne["mode"],
                "libelle_mode": vetement.MODES[ligne["mode"]],
                "chez": prenom(ligne["proprietaire_nom"]),
                "taille": ligne["taille"],
                "adresse": url_for("garde_robe.page_vetement", identifiant=ligne["id"]),
            })
    return resultat


def sections(moi):
    maintenant = datetime.now()
    filles = fenetres(moi)
    compte = identite(utilisatrice.trouver_par_id(moi))
    return {
        "moi": compte,
        "prenom": compte["prenom"],
        "soir": est_le_soir(maintenant),
        "filles": filles,
        "combien": NOMBRES.get(len(filles)),
        "sorties": sorties(moi, maintenant),
        "tenues": tenues(moi, maintenant),
        "besoins": {code: BESOINS[code] for code in BESOINS_RAPIDES},
    }
