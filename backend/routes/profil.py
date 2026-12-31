from collections import Counter
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint, current_app, jsonify, redirect, render_template, request,
    send_from_directory, session, url_for,
)

from modeles import (
    amitie, contact, interet, moderation, photo_profil, post, utilisatrice, vetement,
)
from routes.contacts import LONGUEUR_CONTACT, contacts_du_profil
from routes.garde_robe import vers_json as vetement_json
from routes.interets import resume
from routes.outils import adresse_photo, couleur_sure, exiger_connexion, initiales, telephone_valide
from routes.rencontres import identite, photos_par_type

bp = Blueprint("profil", __name__)

LONGUEUR_DESCRIPTION = 300
PROMO_MIN, PROMO_MAX = 1950, 2050
DEBUT_JPEG = b"\xff\xd8\xff"
MOIS = ("janv.", "févr.", "mars", "avril", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc.")


def date_courte(texte):
    if not texte:
        return None
    quand = datetime.strptime(texte, "%Y-%m-%d %H:%M")
    return {"jour": quand.day, "mois": MOIS[quand.month - 1]}


def vers_tuile(ligne):
    return {
        "id": ligne["id"],
        "avec_photo": bool(ligne["avec_photo"]),
        "photo": adresse_photo(ligne["photo"]),
        "plusieurs_photos": ligne["photos_suivantes"] > 0,
        "couleur": couleur_sure(ligne["couleur_photo"]),
        "contenu": ligne["titre"] or ligne["contenu"],
        "type": ligne["type"],
        "anonyme": bool(ligne["anonyme"]),
        "reservee": bool(ligne["reservee"]),
        "lieu": ligne["lieu"],
        "date": date_courte(ligne["date_evenement"]),
        "officiel": bool(ligne["officiel"]),
        "resolue": bool(ligne["resolue"]),
    }


def afficher_profil(compte, est_moi):
    moi = session["utilisatrice_id"]
    lien_amitie = None if est_moi else amitie.etat(moi, compte["id"])
    est_proche = est_moi or lien_amitie == "amies"
    amies = amitie.lister_amies(compte["id"])
    publications = [
        vers_tuile(ligne)
        for ligne in post.lister_par_auteur(compte["id"], moi, avec_anonymes=est_moi)
    ]
    # Personnelles : sur le profil d'une autre, elles ne sont même pas envoyées au navigateur.
    enregistrees = [vers_tuile(ligne) for ligne in post.lister_enregistrees(moi)] if est_moi else []
    vetements = [
        vetement_json(ligne)
        for ligne in vetement.lister(
            session["utilisatrice_id"], proprietaire_id=compte["id"], limite=100
        )
    ]
    ecole = compte["ecole"]
    if compte["promo"]:
        ecole = f"{ecole} · promo {compte['promo']}"
    return render_template(
        "profil.html",
        est_moi=est_moi,
        identifiant=compte["id"],
        en_sourdine=(
            not est_moi
            and moderation.est_en_sourdine(session["utilisatrice_id"], compte["id"])
        ),
        nom=compte["nom"],
        prenom=compte["nom"].split()[0],
        officielle=bool(compte["officielle"]),
        amitie=lien_amitie,
        nb_amies=len(amies),
        # Tout le monde voit le nombre. Les noms ne partent au navigateur que pour elle et ses amies.
        amies=[{**identite(ligne), "moi": ligne["id"] == moi} for ligne in amies] if est_proche else None,
        nb_demandes=len(amitie.demandes_recues(moi)) if est_moi else 0,
        nb_sourdines=len(moderation.lister_sourdines(moi)) if est_moi else 0,
        contacts=contacts_du_profil(compte, est_proche),
        types_contact=[
            {"code": code, "visibilite": contact.visibilite_par_defaut(code), **infos}
            for code, infos in contact.TYPES.items()
        ],
        longueur_contact=LONGUEUR_CONTACT,
        ecole=ecole,
        promo=compte["promo"],
        promo_min=PROMO_MIN,
        promo_max=PROMO_MAX,
        photo=adresse_photo(compte["photo"]),
        description=compte["description"],
        longueur_max=LONGUEUR_DESCRIPTION,
        initiales=initiales(compte["nom"]),
        depuis_rencontres=(
            not est_moi and not compte["officielle"] and request.args.get("depuis") == "rencontres"
            and lien_amitie not in ("amies", "envoyee")
        ),
        groupes_photos=[
            (photo_profil.TYPES.get(code, photo_profil.SANS_TYPE)[1], photos)
            for code, photos in photos_par_type(compte["id"]).items()
        ],
        publications=publications,
        nb_publications=len(publications),
        enregistrees=enregistrees,
        interets=resume(interet.lister_gouts(
            compte["id"], None if est_moi else session["utilisatrice_id"]
        )),
        telephone=compte["telephone"] if est_moi else None,
        vetements=vetements,
        categories=vetement.CATEGORIES,
        nombres_vetements=Counter(v["categorie"] for v in vetements),
    )


@bp.get("/profil")
def page_profil():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None:
        return redirect(url_for("auth.page_connexion"))
    compte = utilisatrice.trouver_par_id(identifiant)
    if compte is None:
        session.clear()
        return redirect(url_for("auth.page_connexion"))
    return afficher_profil(compte, est_moi=True)


@bp.get("/profil/<int:identifiant>")
def page_profil_autre(identifiant):
    if "utilisatrice_id" not in session:
        return redirect(url_for("auth.page_connexion"))
    if identifiant == session["utilisatrice_id"]:
        return redirect(url_for("profil.page_profil"))
    compte = utilisatrice.trouver_par_id(identifiant)
    if compte is None:
        return render_template("introuvable.html"), 404
    return afficher_profil(compte, est_moi=False)


def compte_connecte():
    identifiant = session.get("utilisatrice_id")
    return None if identifiant is None else utilisatrice.trouver_par_id(identifiant)


@bp.post("/profil/modifier")
def modifier_profil():
    compte = compte_connecte()
    if compte is None:
        session.clear()
        return redirect(url_for("auth.page_connexion"))
    description = request.form.get("description", "").replace("\r\n", "\n").strip()
    promo = request.form.get("promo", "").strip()
    if not promo:
        promo = None
    elif promo.isdecimal() and PROMO_MIN <= int(promo) <= PROMO_MAX:
        promo = int(promo)
    else:
        promo = compte["promo"]  # valeur invalide : on garde l'ancienne
    telephone = request.form.get("telephone", "").strip()
    if telephone:
        telephone = telephone_valide(telephone) or compte["telephone"]
    utilisatrice.modifier(
        compte["id"], description[:LONGUEUR_DESCRIPTION] or None, promo, telephone or None
    )
    return redirect(url_for("profil.page_profil"))


def effacer_fichier(nom_fichier):
    if nom_fichier:
        (Path(current_app.config["UPLOADS"]) / nom_fichier).unlink(missing_ok=True)


@bp.post("/api/profil/photo")
def changer_photo():
    compte = compte_connecte()
    if compte is None:
        return jsonify({"erreur": "non connectee"}), 401
    fichier = request.files.get("photo")
    contenu = fichier.read() if fichier else b""
    # Le navigateur convertit toujours la photo en JPEG (voir profil.js).
    if not contenu.startswith(DEBUT_JPEG):
        return jsonify({"erreur": "image JPEG attendue"}), 400
    dossier = Path(current_app.config["UPLOADS"])
    dossier.mkdir(parents=True, exist_ok=True)
    nom_fichier = f"{uuid4().hex}.jpg"
    (dossier / nom_fichier).write_bytes(contenu)
    utilisatrice.modifier_photo(compte["id"], nom_fichier)
    effacer_fichier(compte["photo"])
    return jsonify({"photo": adresse_photo(nom_fichier)})


@bp.delete("/api/profil/photo")
def retirer_photo():
    compte = compte_connecte()
    if compte is None:
        return jsonify({"erreur": "non connectee"}), 401
    utilisatrice.modifier_photo(compte["id"], None)
    effacer_fichier(compte["photo"])
    return jsonify({"photo": None})


@bp.get("/photos/<nom_fichier>")
def photo(nom_fichier):
    if "utilisatrice_id" not in session:
        return redirect(url_for("auth.page_connexion"))
    return send_from_directory(current_app.config["UPLOADS"], nom_fichier)


@bp.get("/profil/sourdine")
def page_sourdine():
    """Personnelle : une fille mise en sourdine n'en est jamais informée."""
    refus = exiger_connexion()
    if refus:
        return refus
    lignes = moderation.lister_sourdines(session["utilisatrice_id"])
    return render_template("sourdine.html", profils=[identite(ligne) for ligne in lignes])
