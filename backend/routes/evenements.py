from datetime import datetime

from flask import Blueprint, jsonify, render_template, request, session

from modeles import evenement, post
from routes.accueil import vers_json
from routes.outils import exiger_connexion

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


@bp.route("/api/evenements/<int:identifiant>/participation", methods=["PUT", "DELETE"])
def participer(identifiant):
    moi = session["utilisatrice_id"]
    ligne = post.trouver(moi, identifiant)
    if ligne is None or ligne["type"] != "evenement":
        return jsonify({"erreur": "Événement introuvable."}), 404
    if not ligne["avec_bouton"]:
        return jsonify({"erreur": "Cet événement n'a pas de bouton."}), 400
    participe = request.method == "PUT"
    if participe:
        evenement.participer(identifiant, moi)
    else:
        evenement.ne_plus_participer(identifiant, moi)
    return jsonify({"participe": participe, "participantes": evenement.compter(identifiant)})
