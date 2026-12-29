from flask import Blueprint, jsonify, render_template, request, session, url_for

from modeles import recherche, vetement
from routes.accueil import vers_json
from routes.garde_robe import vers_json as vetement_json
from routes.outils import adresse_photo, exiger_connexion, initiales

bp = Blueprint("recherche", __name__)
bp.before_request(exiger_connexion)

APERCU = 6
COMPLET = 40

# Depuis un onglet, la loupe ne cherche que dans cet onglet : /recherche?genre=evenements.
# Rencontres n'est pas là (pas de loupe), ni Garde-robe (sa vitrine a déjà sa recherche).
CIBLES = {
    "publications": {
        "onglet": "fil", "page": "accueil.page_fil", "retour": "Le fil",
        "titre": "Chercher une publication", "exemple": "Un mot, un prénom…",
        "idees": ("stage", "chantier", "lecture", "course"),
    },
    "evenements": {
        "onglet": "evenements", "page": "evenements.page_evenements", "retour": "Événements",
        "titre": "Chercher un événement", "exemple": "Une soirée, une ville, une école…",
        "idees": ("soirée", "gala", "escalade", "salsa", "Paris"),
    },
    "entraide": {
        "onglet": "entraide", "page": "entraide.page_entraide", "retour": "Entraide",
        "titre": "Chercher dans l'entraide", "exemple": "Une perceuse, une relecture…",
        "idees": ("raclette", "stage", "perceuse", "plantes"),
    },
    "profils": {
        "onglet": "profil", "page": "profil.page_profil", "retour": "Mon profil",
        "titre": "Chercher un profil", "exemple": "Un prénom, une école…",
        "idees": ("ENPC", "Centrale", "Mines", "ENSTA", "Polytechnique"),
    },
}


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
    genre = request.args.get("genre")
    return render_template("recherche.html", genre=genre, cible=CIBLES.get(genre))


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
