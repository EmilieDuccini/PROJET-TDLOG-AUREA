from flask import Blueprint, jsonify, request, session, url_for

from modeles import commentaire, post, utilisatrice
from routes.outils import adresse_photo, initiales

bp = Blueprint("commentaires", __name__)

LONGUEUR_COMMENTAIRE = 300


def vers_json(ligne):
    if ligne["autrice_anonyme"]:
        return {
            "id": ligne["id"],
            "a_moi": ligne["auteur_id"] == session.get("utilisatrice_id"),
            "auteur": "L'autrice (anonyme)",
            "profil": None,
            "initiales": "?",
            "photo_profil": None,
            "contenu": ligne["contenu"],
            "date": ligne["date_creation"],
        }
    return {
        "id": ligne["id"],
        "a_moi": ligne["auteur_id"] == session.get("utilisatrice_id"),
        "auteur": ligne["auteur_nom"],
        "profil": url_for("profil.page_profil_autre", identifiant=ligne["auteur_id"]),
        "initiales": initiales(ligne["auteur_nom"]),
        "photo_profil": adresse_photo(ligne["auteur_photo"]),
        "contenu": ligne["contenu"],
        "date": ligne["date_creation"],
    }


@bp.before_request
def verifier_connexion():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None or utilisatrice.trouver_par_id(identifiant) is None:
        return jsonify({"erreur": "non connectee"}), 401


@bp.get("/api/posts/<int:post_id>/commentaires")
def lister(post_id):
    if not post.est_visible(post_id, session["utilisatrice_id"]):
        return jsonify({"erreur": "publication introuvable"}), 404
    return jsonify({"commentaires": [vers_json(ligne) for ligne in commentaire.lister(post_id)]})


@bp.post("/api/posts/<int:post_id>/commentaires")
def ajouter(post_id):
    if not post.est_visible(post_id, session["utilisatrice_id"]):
        return jsonify({"erreur": "publication introuvable"}), 404
    donnees = request.get_json(silent=True)
    contenu = donnees.get("contenu") if isinstance(donnees, dict) else None
    if not isinstance(contenu, str) or not contenu.strip():
        return jsonify({"erreur": "commentaire vide"}), 400
    contenu = contenu.strip()
    if len(contenu) > LONGUEUR_COMMENTAIRE:
        return jsonify({"erreur": "commentaire trop long"}), 400
    identifiant = commentaire.creer(post_id, session["utilisatrice_id"], contenu)
    return jsonify(vers_json(commentaire.trouver_par_id(identifiant))), 201


@bp.delete("/api/commentaires/<int:identifiant>")
def supprimer(identifiant):
    if not commentaire.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "commentaire introuvable"}), 404
    return jsonify({"supprime": True})
