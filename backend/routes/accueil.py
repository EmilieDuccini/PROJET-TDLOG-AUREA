from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import post
from routes.outils import couleur_sure, initiales

bp = Blueprint("accueil", __name__)

TAILLE_PAGE = 5


def est_connectee():
    return session.get("utilisatrice_id") is not None


def ecole_promo(ligne):
    if ligne["auteur_promo"]:
        return f"{ligne['auteur_ecole']} · promo {ligne['auteur_promo']}"
    return ligne["auteur_ecole"]


def vers_json(ligne):
    return {
        "id": ligne["id"],
        "auteur": ligne["auteur_nom"],
        "initiales": initiales(ligne["auteur_nom"]),
        "ecole": ecole_promo(ligne),
        "contenu": ligne["contenu"],
        "avec_photo": bool(ligne["avec_photo"]),
        "couleur_photo": couleur_sure(ligne["couleur_photo"]),
        "likes": ligne["nb_likes"],
        "commentaires": ligne["nb_commentaires"],
        "date": ligne["date_creation"],
    }


@bp.get("/")
@bp.get("/accueil")
def page_accueil():
    if not est_connectee():
        return redirect(url_for("auth.page_connexion"))
    return render_template("accueil.html")


@bp.get("/api/posts")
def api_posts():
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    avant = request.args.get("avant", type=int)
    lignes = post.lister(avant, TAILLE_PAGE + 1)
    il_en_reste = len(lignes) > TAILLE_PAGE
    lignes = lignes[:TAILLE_PAGE]
    return jsonify({
        "posts": [vers_json(ligne) for ligne in lignes],
        "suivant": lignes[-1]["id"] if il_en_reste else None,
    })
