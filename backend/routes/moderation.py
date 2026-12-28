from flask import Blueprint, jsonify, request, session

from modeles import moderation, post, utilisatrice

bp = Blueprint("moderation", __name__)


@bp.before_request
def verifier_connexion():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None or utilisatrice.trouver_par_id(identifiant) is None:
        return jsonify({"erreur": "non connectee"}), 401


@bp.get("/api/motifs-signalement")
def motifs():
    return jsonify({"motifs": [
        {"code": code, "libelle": libelle} for code, libelle in moderation.MOTIFS.items()
    ]})


@bp.post("/api/posts/<int:post_id>/signaler")
def signaler(post_id):
    ligne = post.trouver(session["utilisatrice_id"], post_id)
    if ligne is None:
        return jsonify({"erreur": "publication introuvable"}), 404
    if ligne["auteur_id"] == session["utilisatrice_id"]:
        return jsonify({"erreur": "impossible de signaler sa propre publication"}), 400
    donnees = request.get_json(silent=True)
    motif = donnees.get("motif") if isinstance(donnees, dict) else None
    if motif not in moderation.MOTIFS:
        return jsonify({"erreur": "motif inconnu"}), 400
    moderation.signaler(post_id, session["utilisatrice_id"], motif)
    return jsonify({"signale": True}), 201


@bp.route("/api/utilisatrices/<int:identifiant>/sourdine", methods=["PUT", "DELETE"])
def sourdine(identifiant):
    moi = session["utilisatrice_id"]
    if identifiant == moi:
        return jsonify({"erreur": "impossible de se mettre en sourdine"}), 400
    if utilisatrice.trouver_par_id(identifiant) is None:
        return jsonify({"erreur": "utilisatrice introuvable"}), 404
    en_sourdine = request.method == "PUT"
    if en_sourdine:
        moderation.mettre_en_sourdine(moi, identifiant)
    else:
        moderation.retirer_sourdine(moi, identifiant)
    return jsonify({"en_sourdine": en_sourdine})
