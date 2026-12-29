from datetime import datetime

from flask import Blueprint, jsonify, render_template, request, session

from modeles import evenement, post
from routes.accueil import vers_json
from routes.outils import exiger_connexion
from routes.rencontres import identite
from routes.residence import pied_de_sortie, visage

bp = Blueprint("evenements", __name__)
bp.before_request(exiger_connexion)

# Les onglets de la page, et ce que chacun demande au modèle.
FILTRES = {
    "soirees": {"officiel": 1},
    "entre-nous": {"officiel": 0},
    "mes-amies": {"avec_amies": True},
    "seule": {"seule": True},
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


def etat(identifiant, moi, participe):
    """Ce qui change sur la carte de l'événement après un clic."""
    return {
        "participe": participe,
        "participantes": evenement.compter(identifiant),
        **evenement.etat_seule(identifiant, moi),
    }


def vers_visages(personnes):
    return [{**visage(personne), "ecole": identite(personne)["ecole"]} for personne in personnes]


@bp.get("/api/evenements/<int:identifiant>/participantes")
def participantes(identifiant):
    """Le menu ouvert depuis le nombre d'intéressées : qui vient, avec un lien vers chaque profil.

    Celles qui viennent seules ne sont mises à part que pour une fille qui vient seule aussi.
    """
    moi = session["utilisatrice_id"]
    _, erreur = trouver_evenement(identifiant)
    if erreur:
        return erreur
    seules = evenement.lister_seules(identifiant, moi)
    deja_citees = {personne["id"] for personne in seules}
    autres = [p for p in evenement.lister_autres(identifiant, moi) if p["id"] not in deja_citees]
    return jsonify({"seules": vers_visages(seules), "autres": vers_visages(autres)})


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
    return jsonify(etat(identifiant, moi, participe))


@bp.route("/api/evenements/<int:identifiant>/seule", methods=["PUT", "DELETE"])
def venir_seule(identifiant):
    """« Je viens seule » : je participe, et les autres filles seules me voient (et moi, elles)."""
    moi = session["utilisatrice_id"]
    ligne, erreur = trouver_evenement(identifiant)
    if erreur:
        return erreur
    participe = request.method == "PUT"
    if participe:
        evenement.venir_seule(identifiant, moi)
    else:
        evenement.ne_plus_participer(identifiant, moi)
    # L'accueil et les cartes n'affichent pas la même chose : chacun prend sa partie.
    return jsonify({"sortie": pied_de_sortie(ligne, moi), "evenement": etat(identifiant, moi, participe)})
