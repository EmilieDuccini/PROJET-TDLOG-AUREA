from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import post, utilisatrice
from routes.outils import couleur_sure, initiales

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
    lignes = post.lister(avant, TAILLE_PAGE + 1)
    il_en_reste = len(lignes) > TAILLE_PAGE
    lignes = lignes[:TAILLE_PAGE]
    return jsonify({
        "posts": [vers_json(ligne) for ligne in lignes],
        "suivant": lignes[-1]["id"] if il_en_reste else None,
    })


@bp.post("/api/posts/<int:identifiant>/supprimer")
def supprimer_post(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    if not post.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "publication introuvable"}), 404
    return jsonify({"supprime": True})
