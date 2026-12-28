"""Moyens de contact affichés en haut du profil. AURÉA n'a pas de messagerie :
on copie un numéro ou un pseudo, puis on s'écrit sur l'application de son choix."""
from flask import Blueprint, jsonify, request, session

from modeles import contact
from routes.outils import exiger_connexion, telephone_valide

bp = Blueprint("contacts", __name__)
bp.before_request(exiger_connexion)

CONTACTS_MAX = 8
LONGUEUR_CONTACT = 100
AVEC_NUMERO = ("telephone", "whatsapp")
AVEC_PSEUDO = ("instagram", "snapchat", "telegram")


def contacts_du_profil(compte):
    """Sans contact choisi, on affiche l'adresse email du compte."""
    lignes = contact.lister(compte["id"]) or [{"id": None, "type": "email", "valeur": compte["email"]}]
    return [
        {
            "id": ligne["id"],
            "libelle": contact.TYPES[ligne["type"]]["libelle"],
            "icone": contact.TYPES[ligne["type"]]["icone"],
            "valeur": ligne["valeur"],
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
    contact.ajouter(moi, donnees["type"], valeur)
    return jsonify({"ajoute": True}), 201


@bp.delete("/api/contacts/<int:identifiant>")
def supprimer_contact(identifiant):
    if not contact.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "Contact introuvable."}), 404
    return jsonify({"supprime": True})
