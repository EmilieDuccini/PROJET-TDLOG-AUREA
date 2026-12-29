from flask import Blueprint, jsonify, render_template, request, session, url_for

from modeles import entraide, post, utilisatrice
from routes.accueil import LONGUEUR_TITRE, contact, identite, vers_json
from routes.auth import ECOLES
from routes.contacts import decrire, lire_contact
from routes.outils import adresse_photo, exiger_connexion, initiales

bp = Blueprint("entraide", __name__)
bp.before_request(exiger_connexion)

LONGUEUR_MESSAGE = 300


def lire_json(champ, longueur):
    donnees = request.get_json(silent=True)
    valeur = donnees.get(champ) if isinstance(donnees, dict) else None
    return valeur.strip()[:longueur] if isinstance(valeur, str) else ""


@bp.get("/entraide")
def page_entraide():
    return render_template(
        "entraide.html",
        besoins=entraide.BESOINS,
        campus=ECOLES,
        mon_campus=utilisatrice.trouver_par_id(session["utilisatrice_id"])["ecole"],
    )


@bp.get("/api/entraide/urgences")
def api_urgences():
    lignes = entraide.lister_urgences(session["utilisatrice_id"])
    return jsonify({"posts": [vers_json(ligne) for ligne in lignes]})


@bp.post("/api/entraide/urgences")
def demander():
    besoin = lire_json("besoin", 30)
    campus = lire_json("campus", LONGUEUR_TITRE)
    if besoin not in entraide.BESOINS:
        return jsonify({"erreur": "Besoin inconnu."}), 400
    if not campus:
        return jsonify({"erreur": "Indique ton campus."}), 400
    choisi, erreur = lire_contact(request.get_json(silent=True))
    if erreur:
        return jsonify({"erreur": erreur}), 400
    identifiant = post.creer(
        session["utilisatrice_id"],
        "",
        anonyme=True,
        entraide={
            "titre": entraide.BESOINS[besoin]["libelle"], "lieu": campus, "besoin": besoin,
            "contact_type": choisi[0], "contact_valeur": choisi[1],
        },
    )
    return jsonify({"id": identifiant}), 201


def trouver_entraide(identifiant):
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    return ligne if ligne is not None and ligne["type"] == "entraide" else None


@bp.post("/api/entraide/<int:identifiant>/aides")
def aider(identifiant):
    ligne = trouver_entraide(identifiant)
    if ligne is None:
        return jsonify({"erreur": "Demande introuvable."}), 404
    if ligne["auteur_id"] == session["utilisatrice_id"]:
        return jsonify({"erreur": "C'est ta propre demande."}), 400
    if ligne["resolue"]:
        return jsonify({"erreur": "Cette demande est déjà réglée."}), 409
    if entraide.est_expiree(identifiant):
        return jsonify({"erreur": "Cette demande a plus de 24 h."}), 409
    message = lire_json("message", LONGUEUR_MESSAGE)
    if not message and ligne["besoin"] is not None:
        message = "Je peux t'aider !"
    if not message:
        return jsonify({"erreur": "Écris un petit message."}), 400
    choisi, erreur = lire_contact(request.get_json(silent=True))
    if erreur:
        return jsonify({"erreur": erreur}), 400
    entraide.aider(identifiant, session["utilisatrice_id"], message, choisi)
    return jsonify({"contact": contact(trouver_entraide(identifiant))}), 201


@bp.delete("/api/entraide/<int:identifiant>/aides")
def retirer_mon_aide(identifiant):
    if not entraide.retirer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "Elle t'a déjà dit oui : préviens-la directement."}), 409
    return jsonify({"retiree": True})


@bp.post("/api/entraide/<int:identifiant>/aides/<int:aide>/accepter")
def accepter(identifiant, aide):
    ligne = trouver_entraide(identifiant)
    if ligne is None or ligne["auteur_id"] != session["utilisatrice_id"]:
        return jsonify({"erreur": "Demande introuvable."}), 404
    if ligne["resolue"]:
        return jsonify({"erreur": "Cette demande est déjà réglée."}), 409
    choisi, erreur = lire_contact(request.get_json(silent=True))
    if erreur:
        return jsonify({"erreur": erreur}), 400
    if not entraide.accepter(identifiant, aide, choisi):
        return jsonify({"erreur": "Cette proposition n'est plus en attente."}), 409
    return jsonify({"acceptee": True})


@bp.put("/api/entraide/<int:identifiant>/resolue")
def resoudre(identifiant):
    ligne = trouver_entraide(identifiant)
    if ligne is None or ligne["auteur_id"] != session["utilisatrice_id"]:
        return jsonify({"erreur": "Demande introuvable."}), 404
    entraide.resoudre(identifiant)
    return jsonify({"resolue": True})


def aide_recue(aide):
    return {
        "id": aide["id"],
        "auteur": aide["auteur_nom"],
        "profil": url_for("profil.page_profil_autre", identifiant=aide["aidante_id"]),
        "initiales": initiales(aide["auteur_nom"]),
        "photo_profil": adresse_photo(aide["auteur_photo"]),
        "message": aide["message"],
        "acceptee": bool(aide["acceptee"]),
        "nouvelle": not aide["vue"],
        "contact": decrire(aide["contact_type"], aide["contact_valeur"]),
        "le_mien": decrire(aide["reponse_type"], aide["reponse_valeur"]),
    }


def aide_donnee(aide):
    return {
        "id": aide["post_id"],
        "titre": aide["titre"],
        "lieu": aide["lieu"],
        "date_besoin": aide["date_besoin"],
        "besoin": aide["besoin"],
        "resolue": bool(aide["resolue"]),
        **identite(aide, devoilee=bool(aide["acceptee"])),
        "message": aide["message"],
        "acceptee": bool(aide["acceptee"]),
        "nouvelle": not aide["vue_aidante"],
        "contact": decrire(aide["reponse_type"], aide["reponse_valeur"]),
        "le_mien": decrire(aide["contact_type"], aide["contact_valeur"]),
    }


@bp.get("/entraide/coups-de-main")
def page_coups_de_main():
    """Tout ce qu'on m'a proposé et tout ce que j'ai proposé, au même endroit."""
    moi = session["utilisatrice_id"]
    demandes = [
        {**vers_json(ligne), "aides": [aide_recue(aide) for aide in entraide.lister_aides(ligne["id"])]}
        for ligne in entraide.mes_demandes(moi)
    ]
    donnees = [aide_donnee(aide) for aide in entraide.mes_aides(moi)]
    nouvelles = {
        "recues": sum(
            aide["nouvelle"] for demande in demandes if not demande["entraide"]["resolue"]
            for aide in demande["aides"]
        ),
        "donnees": sum(aide["nouvelle"] for aide in donnees),
    }
    entraide.marquer_vues(moi)
    onglet = request.args.get("onglet")
    if onglet not in nouvelles:
        onglet = "donnees" if nouvelles["donnees"] and not nouvelles["recues"] else "recues"
    return render_template(
        "coups_de_main.html", demandes=demandes, donnees=donnees, nouvelles=nouvelles, onglet=onglet,
    )
