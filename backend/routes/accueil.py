from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import post, utilisatrice
from routes.outils import adresse_photo, couleur_sure, initiales

bp = Blueprint("accueil", __name__)

TAILLE_PAGE = 5
LONGUEUR_POST = 500


def est_connectee():
    return session.get("utilisatrice_id") is not None


def ecole_promo(ligne):
    if ligne["auteur_promo"]:
        return f"{ligne['auteur_ecole']} · promo {ligne['auteur_promo']}"
    return ligne["auteur_ecole"]


def vers_json(ligne):
    return {
        "id": ligne["id"],
        "a_moi": ligne["auteur_id"] == session.get("utilisatrice_id"),
        "auteur": ligne["auteur_nom"],
        "profil": url_for("profil.page_profil_autre", identifiant=ligne["auteur_id"]),
        "initiales": initiales(ligne["auteur_nom"]),
        "photo_profil": adresse_photo(ligne["auteur_photo"]),
        "ecole": ecole_promo(ligne),
        "contenu": ligne["contenu"],
        "avec_photo": bool(ligne["avec_photo"]),
        "couleur_photo": couleur_sure(ligne["couleur_photo"]),
        "likes": ligne["nb_likes"],
        "aime_par_moi": bool(ligne["aime_par_moi"]),
        "commentaires": ligne["nb_commentaires"],
        "date": ligne["date_creation"],
    }


@bp.get("/")
@bp.get("/accueil")
def page_accueil():
    if not est_connectee():
        return redirect(url_for("auth.page_connexion"))
    return render_template("accueil.html", longueur_max=LONGUEUR_POST)


@bp.post("/publier")
def publier():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None or utilisatrice.trouver_par_id(identifiant) is None:
        session.clear()
        return redirect(url_for("auth.page_connexion"))
    contenu = request.form.get("contenu", "").replace("\r\n", "\n").strip()
    if contenu:
        post.creer(identifiant, contenu[:LONGUEUR_POST])
    return redirect(url_for("accueil.page_accueil"))


@bp.get("/api/posts")
def api_posts():
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    avant = request.args.get("avant", type=int)
    lignes = post.lister(session["utilisatrice_id"], avant, TAILLE_PAGE + 1)
    il_en_reste = len(lignes) > TAILLE_PAGE
    lignes = lignes[:TAILLE_PAGE]
    return jsonify({
        "posts": [vers_json(ligne) for ligne in lignes],
        "suivant": lignes[-1]["id"] if il_en_reste else None,
    })


@bp.get("/api/posts/<int:identifiant>")
def api_post(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    if ligne is None:
        return jsonify({"erreur": "publication introuvable"}), 404
    return jsonify(vers_json(ligne))


@bp.post("/api/posts/<int:identifiant>/supprimer")
def supprimer_post(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    if not post.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "publication introuvable"}), 404
    return jsonify({"supprime": True})


@bp.route("/api/posts/<int:identifiant>/aime", methods=["PUT", "DELETE"])
def aimer_post(identifiant):
    lectrice = session.get("utilisatrice_id")
    if lectrice is None or utilisatrice.trouver_par_id(lectrice) is None:
        return jsonify({"erreur": "non connectee"}), 401
    if not post.existe(identifiant):
        return jsonify({"erreur": "publication introuvable"}), 404
    aime = request.method == "PUT"
    if aime:
        post.aimer(identifiant, lectrice)
    else:
        post.ne_plus_aimer(identifiant, lectrice)
    return jsonify({"aime_par_moi": aime, "likes": post.compter_likes(identifiant)})
