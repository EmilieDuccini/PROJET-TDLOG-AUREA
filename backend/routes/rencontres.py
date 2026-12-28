"""Onglet Rencontres : une pile de profils. On passe, ou on propose de devenir amies.

Passer est toujours secret : l'autre personne n'en est jamais informée, et rien dans
les réponses de l'API ne dit qu'une demande a été vue, passée ou ignorée.
"""
from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import amitie, interet, photo_profil, rencontre, utilisatrice
from modeles.catalogue import QUESTIONS
from routes.contacts import contacts_du_profil
from routes.outils import (
    adresse_photo, effacer_photo, est_jpeg, exiger_connexion, initiales, ranger_photo,
    texte_formulaire,
)

bp = Blueprint("rencontres", __name__)
bp.before_request(exiger_connexion)

PROFILS_PAR_PILE = 20
COMMUNS_AFFICHES = 5
LONGUEUR_LEGENDE = 60
IDEES_PHOTOS = ["Ta passion", "Ton endroit préféré", "Toi en action", "Un beau souvenir",
                "Ton animal", "Ton dernier projet"]


def identite(compte):
    ecole = compte["ecole"]
    if compte["promo"]:
        ecole = f"{ecole} · promo {compte['promo']}"
    return {
        "id": compte["id"],
        "nom": compte["nom"],
        "prenom": compte["nom"].split()[0],
        "ecole": ecole,
        "initiales": initiales(compte["nom"]),
        "photo": adresse_photo(compte["photo"]),
    }


def photos_vers_json(utilisatrice_id):
    return [
        {"id": ligne["id"], "adresse": adresse_photo(ligne["fichier"]), "legende": ligne["legende"]}
        for ligne in photo_profil.lister(utilisatrice_id)
    ]


def carte(profil):
    compte = profil["compte"]
    return {
        **identite(compte),
        "description": compte["description"],
        "photos": photos_vers_json(compte["id"]),
        "communs": profil["communs"][:COMMUNS_AFFICHES],
        "nb_communs": len(profil["communs"]),
        "a_demande": bool(compte["a_demande"]),
        "adresse": url_for("profil.page_profil_autre", identifiant=compte["id"], depuis="rencontres"),
    }


def pile(moi):
    return {
        "profils": [carte(profil) for profil in rencontre.proposer(moi, PROFILS_PAR_PILE)],
        "passees": amitie.compter_passees(moi),
    }


@bp.get("/rencontres")
def page_rencontres():
    moi = session["utilisatrice_id"]
    if not utilisatrice.trouver_par_id(moi)["photos_proposees"]:
        return redirect(url_for("rencontres.page_photos"))
    vues = interet.questions_vues(moi)
    if not vues:
        return redirect(url_for("interets.page_questions"))
    return render_template(
        "rencontres.html",
        pile=pile(moi),
        questions_restantes=len(QUESTIONS.keys() - vues.keys()),
    )


@bp.get("/rencontres/amies")
def page_amies():
    moi = session["utilisatrice_id"]
    demandes = [{**identite(ligne), "nouvelle": not ligne["vue"]} for ligne in amitie.demandes_recues(moi)]
    amies = [
        {
            **identite(ligne),
            "nouvelle": not ligne["vue"],
            "contacts": contacts_du_profil(ligne, est_proche=True),
        }
        for ligne in amitie.lister_amies(moi)
    ]
    amitie.marquer_vues(moi)
    return render_template("amies.html", demandes=demandes, amies=amies)


@bp.get("/rencontres/photos")
def page_photos():
    compte = utilisatrice.trouver_par_id(session["utilisatrice_id"])
    return render_template(
        "photos.html",
        photos=photos_vers_json(compte["id"]),
        idees=IDEES_PHOTOS,
        photos_max=photo_profil.PHOTOS_MAX,
        longueur_legende=LONGUEUR_LEGENDE,
        premiere_fois=not compte["photos_proposees"],
    )


@bp.post("/rencontres/photos/suite")
def continuer():
    photo_profil.marquer_proposees(session["utilisatrice_id"])
    return redirect(url_for("rencontres.page_rencontres"))


@bp.post("/api/photos-profil")
def ajouter_photo():
    moi = session["utilisatrice_id"]
    fichier = request.files.get("photo")
    octets = fichier.read() if fichier else b""
    if not est_jpeg(octets):
        return jsonify({"erreur": "La photo doit être une image JPEG."}), 400
    if len(photo_profil.lister(moi)) >= photo_profil.PHOTOS_MAX:
        return jsonify({"erreur": f"Tu peux mettre {photo_profil.PHOTOS_MAX} photos au maximum."}), 400
    legende = " ".join(texte_formulaire("legende", LONGUEUR_LEGENDE).split()) or None
    return jsonify({"id": photo_profil.ajouter(moi, ranger_photo(octets), legende)}), 201


@bp.delete("/api/photos-profil/<int:identifiant>")
def supprimer_photo(identifiant):
    fichier = photo_profil.supprimer(identifiant, session["utilisatrice_id"])
    if fichier is None:
        return jsonify({"erreur": "Photo introuvable."}), 404
    effacer_photo(fichier)
    return jsonify({"supprimee": True})


@bp.get("/api/rencontres")
def api_pile():
    return jsonify(pile(session["utilisatrice_id"]))


@bp.put("/api/rencontres/<int:identifiant>")
def choisir(identifiant):
    moi = session["utilisatrice_id"]
    donnees = request.get_json(silent=True)
    choix = donnees.get("choix") if isinstance(donnees, dict) else None
    if choix not in ("amie", "passer"):
        return jsonify({"erreur": "Choix inconnu."}), 400
    compte = utilisatrice.trouver_par_id(identifiant)
    if compte is None or identifiant == moi or compte["officielle"]:
        return jsonify({"erreur": "Profil introuvable."}), 404
    if not amitie.choisir(moi, identifiant, choix):
        return jsonify({"amies": False})
    return jsonify({
        "amies": True,
        "amie": {**identite(compte), "contacts": contacts_du_profil(compte, est_proche=True)},
        "moi": identite(utilisatrice.trouver_par_id(moi)),
    })


@bp.delete("/api/rencontres/<int:identifiant>")
def annuler(identifiant):
    amitie.annuler(session["utilisatrice_id"], identifiant)
    return jsonify({"annule": True})


@bp.delete("/api/amies/<int:identifiant>")
def retirer_amie(identifiant):
    amitie.retirer(session["utilisatrice_id"], identifiant)
    return jsonify({"retiree": True})


@bp.post("/api/rencontres/revoir")
def revoir():
    moi = session["utilisatrice_id"]
    amitie.revoir_passees(moi)
    return jsonify(pile(moi))
