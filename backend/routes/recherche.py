from flask import Blueprint, jsonify, render_template, request, session, url_for

from modeles import recherche, vetement
from routes.accueil import vers_json
from routes.garde_robe import vers_json as vetement_json
from routes.outils import adresse_photo, exiger_connexion, initiales

bp = Blueprint("recherche", __name__)
bp.before_request(exiger_connexion)

APERCU = 6
COMPLET = 40


def profil_json(ligne):
    return {
        "id": ligne["id"],
        "auteur": ligne["nom"],
        "ecole": ligne["ecole"],
        "promo": ligne["promo"],
        "profil": url_for("profil.page_profil_autre", identifiant=ligne["id"]),
        "initiales": initiales(ligne["nom"]),
        "photo_profil": adresse_photo(ligne["photo"]),
    }


@bp.get("/recherche")
def page_recherche():
    return render_template("recherche.html")


@bp.get("/api/recherche")
def api_recherche():
    moi = session["utilisatrice_id"]
    texte = request.args.get("q", "")[:100]
    mots = recherche.decouper(texte)
    genre = request.args.get("genre")
    limite = COMPLET if genre else APERCU

    def posts(type_post):
        return [vers_json(l) for l in recherche.publications(moi, mots, type_post, limite)]

    sources = {
        "profils": lambda: [profil_json(l) for l in recherche.profils(mots, limite)],
        "vetements": lambda: [
            vetement_json(l) for l in vetement.lister(moi, recherche=texte, limite=limite)
        ],
        "evenements": lambda: posts("evenement"),
        "entraide": lambda: posts("entraide"),
        "publications": lambda: posts("classique"),
    }
    if not mots:
        return jsonify({nom: [] for nom in sources})
    return jsonify({
        nom: chercher() if genre in (None, "", nom) else []
        for nom, chercher in sources.items()
    })


@bp.get("/api/utilisatrices")
def api_utilisatrices():
    mots = recherche.decouper(request.args.get("q", "")[:60])
    lignes = recherche.profils(mots, APERCU) if mots else []
    return jsonify({"utilisatrices": [profil_json(ligne) for ligne in lignes]})
