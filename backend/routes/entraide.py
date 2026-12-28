from flask import Blueprint, jsonify, render_template, request, session, url_for

from modeles import entraide, post, utilisatrice
from routes.accueil import LONGUEUR_TITRE, contact, vers_json
from routes.auth import ECOLES
from routes.outils import adresse_photo, exiger_connexion, initiales

bp = Blueprint("entraide", __name__)
bp.before_request(exiger_connexion)

LONGUEUR_MESSAGE = 300


def lire_json(champ, longueur):
    donnees = request.get_json(silent=True)
    valeur = donnees.get(champ) if isinstance(donnees, dict) else None
    return valeur.strip()[:longueur] if isinstance(valeur, str) else ""


@bp.get("/entraide")
def page_entraide():
    return render_template(
        "entraide.html",
        besoins=entraide.BESOINS,
        campus=ECOLES,
        mon_campus=utilisatrice.trouver_par_id(session["utilisatrice_id"])["ecole"],
        mes_demandes=[vers_json(l) for l in entraide.mes_demandes(session["utilisatrice_id"])],
    )


@bp.get("/api/entraide/urgences")
def api_urgences():
    lignes = entraide.lister_urgences(session["utilisatrice_id"])
    return jsonify({"posts": [vers_json(ligne) for ligne in lignes]})


@bp.post("/api/entraide/urgences")
def demander():
    besoin = lire_json("besoin", 30)
    campus = lire_json("campus", LONGUEUR_TITRE)
    if besoin not in entraide.BESOINS:
        return jsonify({"erreur": "Besoin inconnu."}), 400
    if not campus:
        return jsonify({"erreur": "Indique ton campus."}), 400
    identifiant = post.creer(
        session["utilisatrice_id"],
        "",
        anonyme=True,
        entraide={
            "titre": entraide.BESOINS[besoin]["libelle"], "lieu": campus, "besoin": besoin,
        },
    )
    return jsonify({"id": identifiant}), 201


def trouver_entraide(identifiant):
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    return ligne if ligne is not None and ligne["type"] == "entraide" else None


@bp.post("/api/entraide/<int:identifiant>/aides")
def aider(identifiant):
    ligne = trouver_entraide(identifiant)
    if ligne is None:
        return jsonify({"erreur": "Demande introuvable."}), 404
    if ligne["auteur_id"] == session["utilisatrice_id"]:
        return jsonify({"erreur": "C'est ta propre demande."}), 400
    if ligne["resolue"]:
        return jsonify({"erreur": "Cette demande est déjà réglée."}), 409
    if entraide.est_expiree(identifiant):
        return jsonify({"erreur": "Cette demande a plus de 24 h."}), 409
    message = lire_json("message", LONGUEUR_MESSAGE)
    if not message and ligne["besoin"] is not None:
        message = "Je peux t'aider !"
    if not message:
        return jsonify({"erreur": "Écris un petit message."}), 400
    entraide.aider(identifiant, session["utilisatrice_id"], message)
    return jsonify({"contact": contact(trouver_entraide(identifiant))}), 201


@bp.get("/api/entraide/<int:identifiant>/aides")
def lire_aides(identifiant):
    ligne = trouver_entraide(identifiant)
    if ligne is None or ligne["auteur_id"] != session["utilisatrice_id"]:
        return jsonify({"erreur": "Demande introuvable."}), 404
    aides = [
        {
            "auteur": aide["auteur_nom"],
            "profil": url_for("profil.page_profil_autre", identifiant=aide["auteur_id"]),
            "initiales": initiales(aide["auteur_nom"]),
            "photo_profil": adresse_photo(aide["auteur_photo"]),
            "message": aide["message"],
            "date": aide["date_creation"],
        }
        for aide in entraide.lister_aides(identifiant)
    ]
    entraide.marquer_vues(identifiant)
    return jsonify({"aides": aides})


@bp.put("/api/entraide/<int:identifiant>/resolue")
def resoudre(identifiant):
    ligne = trouver_entraide(identifiant)
    if ligne is None or ligne["auteur_id"] != session["utilisatrice_id"]:
        return jsonify({"erreur": "Demande introuvable."}), 404
    entraide.resoudre(identifiant)
    return jsonify({"resolue": True})
