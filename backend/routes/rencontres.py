"""Onglet Rencontres : une pile de profils. On passe, ou on propose de devenir amies.

Passer est toujours secret : l'autre personne n'en est jamais informée, et rien dans
les réponses de l'API ne dit qu'une demande a été vue, passée ou ignorée.
"""
from itertools import zip_longest

from flask import (
    Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for,
)

from modeles import amitie, interet, photo_profil, rencontre, utilisatrice
from routes.contacts import contacts_du_profil
from routes.outils import (
    adresse_photo, effacer_photo, est_jpeg, exiger_connexion, initiales, ranger_photo,
)

bp = Blueprint("rencontres", __name__)
bp.before_request(exiger_connexion)

PROFILS_PAR_PILE = 20
COMMUNS_AFFICHES = 5
LONGUEUR_LEGENDE = 60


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
        {"id": ligne["id"], "adresse": adresse_photo(ligne["fichier"]),
         "legende": ligne["legende"], "type": ligne["type"]}
        for ligne in photo_profil.lister(utilisatrice_id)
    ]


def photos_par_type(utilisatrice_id):
    """Les types qui ont au moins une photo ; None pour celles qui n'en ont pas."""
    rangees = {}
    for photo in photos_vers_json(utilisatrice_id):
        rangees.setdefault(photo["type"], []).append(photo)
    return rangees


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
    if not interet.questions_vues(moi):
        return redirect(url_for("interets.page_questions"))
    return render_template("rencontres.html", pile=pile(moi))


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
    """Une étape avant la première visite de Rencontres, ou la gestion de ses photos depuis son profil."""
    compte = utilisatrice.trouver_par_id(session["utilisatrice_id"])
    rangees = photos_par_type(compte["id"])
    groupes = [
        {"type": code, "titre": titre, "photos": rangees.get(code, [])}
        for code, (titre, _) in photo_profil.TYPES.items()
    ]
    if None in rangees:
        groupes.append({"type": None, "titre": photo_profil.SANS_TYPE[0], "photos": rangees[None]})
    return render_template(
        "photos.html",
        groupes=groupes,
        avec_photos=bool(rangees),
        photos_max=photo_profil.PHOTOS_PAR_TYPE,
        longueur_legende=LONGUEUR_LEGENDE,
        premiere_fois=not compte["photos_proposees"] and request.args.get("depuis") != "profil",
    )


@bp.post("/rencontres/photos/suite")
def continuer():
    photo_profil.marquer_proposees(session["utilisatrice_id"])
    return redirect(url_for("rencontres.page_rencontres"))


@bp.post("/api/photos-profil")
def ajouter_photos():
    """Une ou plusieurs photos du même type, chacune avec sa légende, dans le même ordre."""
    maximum = photo_profil.PHOTOS_PAR_TYPE
    # La limite de config.py est prévue pour une seule photo.
    request.max_content_length = maximum * current_app.config["MAX_CONTENT_LENGTH"]
    moi = session["utilisatrice_id"]
    type_photo = request.form.get("type")
    if type_photo not in photo_profil.TYPES:
        return jsonify({"erreur": "Type de photo inconnu."}), 400
    photos = [fichier.read() for fichier in request.files.getlist("photo")]
    if not photos or not all(est_jpeg(octets) for octets in photos):
        return jsonify({"erreur": "Les photos doivent être des images JPEG."}), 400
    if len(photos_par_type(moi).get(type_photo, [])) + len(photos) > maximum:
        return jsonify({"erreur": f"Tu peux mettre {maximum} photos de chaque type au maximum."}), 400
    legendes = [" ".join(texte.split())[:LONGUEUR_LEGENDE] or None for texte in request.form.getlist("legende")]
    fichiers = [ranger_photo(octets) for octets in photos]
    ajoutees = zip_longest(fichiers, legendes[:len(fichiers)])
    return jsonify({"ids": photo_profil.ajouter(moi, type_photo, ajoutees)}), 201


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
