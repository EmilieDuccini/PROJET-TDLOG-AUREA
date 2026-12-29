"""Moyens de contact affichés en haut du profil. AURÉA n'a pas de messagerie :
on copie un numéro ou un pseudo, puis on s'écrit sur l'application de son choix."""
from flask import Blueprint, jsonify, request, session

from modeles import contact, utilisatrice, visibilite
from routes.outils import exiger_connexion, lire_visibilite, telephone_valide

bp = Blueprint("contacts", __name__)
bp.before_request(exiger_connexion)

CONTACTS_MAX = 8
LONGUEUR_CONTACT = 100
AVEC_NUMERO = ("telephone", "whatsapp")
AVEC_PSEUDO = ("instagram", "snapchat", "telegram")


def decrire(type_contact, valeur):
    """De quoi afficher un contact donné. numero : de quoi appeler ou écrire un SMS, si c'est un téléphone."""
    if type_contact not in contact.TYPES:
        return None
    return {
        "libelle": contact.TYPES[type_contact]["libelle"],
        "icone": contact.TYPES[type_contact]["icone"],
        "valeur": valeur,
        "numero": telephone_valide(valeur) if type_contact == "telephone" else None,
    }


def contacts_du_profil(compte, est_proche):
    """Les contacts à afficher. est_proche : c'est son propre profil, ou celui d'une amie.

    La valeur d'un contact réservé n'est jamais envoyée au navigateur des autres.
    Sans contact choisi, on affiche l'adresse email du compte.
    """
    lignes = contact.lister(compte["id"]) or [{
        "id": None, "type": "email", "valeur": compte["email"], "visibilite": visibilite.TOUTES,
    }]
    return [
        {
            "id": ligne["id"],
            "libelle": contact.TYPES[ligne["type"]]["libelle"],
            "icone": contact.TYPES[ligne["type"]]["icone"],
            "reserve": ligne["visibilite"] == visibilite.AMIES,
            "valeur": (
                ligne["valeur"] if est_proche or ligne["visibilite"] == visibilite.TOUTES else None
            ),
        }
        for ligne in lignes if ligne["type"] in contact.TYPES
    ]


def verifier(type_contact, texte):
    valeur = " ".join(texte.split()) if isinstance(texte, str) else ""
    if type_contact in AVEC_PSEUDO:
        valeur = valeur.removeprefix("@")
    if not valeur:
        return None, "Écris ton contact."
    if len(valeur) > LONGUEUR_CONTACT:
        return None, f"{LONGUEUR_CONTACT} caractères maximum."
    if type_contact in AVEC_NUMERO and telephone_valide(valeur) is None:
        return None, "Ce numéro n'est pas valide."
    if type_contact == "email" and ("@" not in valeur[1:-1] or " " in valeur):
        return None, "Cette adresse mail n'est pas valide."
    return valeur, None


def lire_contact(donnees):
    """Le contact choisi dans une feuille de l'entraide : ((type, valeur), None) ou (None, erreur)."""
    choix = donnees.get("contact") if isinstance(donnees, dict) else None
    if not isinstance(choix, dict) or choix.get("type") not in list(contact.TYPES):
        return None, "Choisis comment te joindre."
    valeur, erreur = verifier(choix["type"], choix.get("valeur"))
    return (None, erreur) if erreur else ((choix["type"], valeur), None)


@bp.get("/api/contacts")
def mes_contacts():
    """Mes contacts, pour en choisir un à donner. Sans rien sur le profil, l'adresse du compte."""
    compte = utilisatrice.trouver_par_id(session["utilisatrice_id"])
    choix = [(ligne["type"], ligne["valeur"]) for ligne in contact.lister(compte["id"])]
    numeros = [telephone_valide(valeur) for type_contact, valeur in choix if type_contact == "telephone"]
    if compte["telephone"] and compte["telephone"] not in numeros:
        choix.append(("telephone", compte["telephone"]))
    if not choix:
        choix.append(("email", compte["email"]))
    return jsonify({
        "contacts": [
            {"type": type_contact, "libelle": contact.TYPES[type_contact]["libelle"], "valeur": valeur}
            for type_contact, valeur in choix if type_contact in contact.TYPES
        ],
        "types": [
            {"code": code, "libelle": infos["libelle"], "exemple": infos["exemple"]}
            for code, infos in contact.TYPES.items()
        ],
        "longueur": LONGUEUR_CONTACT,
    })


@bp.post("/api/contacts")
def ajouter_contact():
    donnees = request.get_json(silent=True)
    if not isinstance(donnees, dict) or donnees.get("type") not in list(contact.TYPES):
        return jsonify({"erreur": "Type de contact inconnu."}), 400
    valeur, erreur = verifier(donnees["type"], donnees.get("valeur"))
    if erreur:
        return jsonify({"erreur": erreur}), 400
    moi = session["utilisatrice_id"]
    if len(contact.lister(moi)) >= CONTACTS_MAX:
        return jsonify({"erreur": f"Tu peux mettre {CONTACTS_MAX} contacts au maximum."}), 400
    contact.ajouter(moi, donnees["type"], valeur, lire_visibilite(donnees, None))
    return jsonify({"ajoute": True}), 201


@bp.put("/api/contacts/<int:identifiant>")
def changer_visibilite(identifiant):
    choix = lire_visibilite(request.get_json(silent=True), None)
    if choix is None:
        return jsonify({"erreur": "Choix inconnu."}), 400
    if not contact.changer_visibilite(identifiant, session["utilisatrice_id"], choix):
        return jsonify({"erreur": "Contact introuvable."}), 404
    return jsonify({"visibilite": choix})


@bp.delete("/api/contacts/<int:identifiant>")
def supprimer_contact(identifiant):
    if not contact.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "Contact introuvable."}), 404
    return jsonify({"supprime": True})
