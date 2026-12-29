from datetime import datetime

from flask import Blueprint, jsonify, render_template, request, session

from modeles import evenement, post
from routes.accueil import vers_json
from routes.outils import exiger_connexion
from routes.residence import pied_de_sortie

bp = Blueprint("evenements", __name__)
bp.before_request(exiger_connexion)

# Les onglets de la page, et ce que chacun demande au modèle.
FILTRES = {
    "soirees": {"officiel": 1},
    "entre-nous": {"officiel": 0},
    "mes-amies": {"avec_amies": True},
}


@bp.get("/evenements")
def page_evenements():
    return render_template("evenements.html")


@bp.get("/api/evenements")
def api_evenements():
    lignes = evenement.lister_a_venir(
        session["utilisatrice_id"],
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        **FILTRES.get(request.args.get("genre"), {}),
    )
    return jsonify({"posts": [vers_json(ligne) for ligne in lignes], "suivant": None})


def trouver_evenement(identifiant):
    """L'événement où l'on peut s'inscrire, ou la réponse d'erreur à renvoyer."""
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    if ligne is None or ligne["type"] != "evenement":
        return None, (jsonify({"erreur": "Événement introuvable."}), 404)
    if not ligne["avec_bouton"]:
        return None, (jsonify({"erreur": "Cet événement n'a pas de bouton."}), 400)
    return ligne, None


@bp.route("/api/evenements/<int:identifiant>/participation", methods=["PUT", "DELETE"])
def participer(identifiant):
    moi = session["utilisatrice_id"]
    _, erreur = trouver_evenement(identifiant)
    if erreur:
        return erreur
    participe = request.method == "PUT"
    if participe:
        evenement.participer(identifiant, moi)
    else:
        evenement.ne_plus_participer(identifiant, moi)
    return jsonify({"participe": participe, "participantes": evenement.compter(identifiant)})


@bp.route("/api/evenements/<int:identifiant>/seule", methods=["PUT", "DELETE"])
def venir_seule(identifiant):
    """« Je viens seule » : je participe, et les autres filles seules me voient (et moi, elles)."""
    moi = session["utilisatrice_id"]
    ligne, erreur = trouver_evenement(identifiant)
    if erreur:
        return erreur
    if request.method == "PUT":
        evenement.venir_seule(identifiant, moi)
    else:
        evenement.ne_plus_participer(identifiant, moi)
    return jsonify(pied_de_sortie(ligne, moi))
