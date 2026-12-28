from datetime import date

from flask import Blueprint, jsonify, render_template, request, session, url_for

from modeles import demande, utilisatrice, vetement
from routes.outils import (
    adresse_photo, effacer_photo, est_jpeg, exiger_connexion, initiales, lire_visibilite,
    ranger_photo, texte_formulaire,
)

bp = Blueprint("garde_robe", __name__)
bp.before_request(exiger_connexion)

TAILLE_PAGE = 12
LONGUEUR_TITRE = 80
LONGUEUR_DESCRIPTION = 500
LONGUEUR_MESSAGE = 300

STATUTS = {
    "en_attente": "En attente",
    "acceptee": "Acceptée",
    "refusee": "Refusée",
    "expiree": "Sans réponse",
    "annulee": "Annulée",
    "terminee": "Terminée",
}


def vers_json(ligne):
    return {
        "id": ligne["id"],
        "adresse": url_for("garde_robe.page_vetement", identifiant=ligne["id"]),
        "titre": ligne["titre"],
        "description": ligne["description"],
        "categorie": ligne["categorie"],
        "libelle": vetement.CATEGORIES.get(ligne["categorie"], ""),
        "taille": ligne["taille"],
        "lieu": ligne["lieu"],
        "mode": ligne["mode"],
        "photo": adresse_photo(ligne["photo"]),
        "disponible": bool(ligne["disponible"]),
        "reservee": bool(ligne["reserve_aux_amies"]),
        "a_moi": ligne["proprietaire_id"] == session.get("utilisatrice_id"),
        "proprietaire": ligne["proprietaire_nom"],
        "ecole": ligne["proprietaire_ecole"],
        "date": ligne["date_creation"],
    }


@bp.get("/garde-robe")
def page_armoire():
    return render_template(
        "garde_robe.html",
        categories=vetement.CATEGORIES,
        nombres=vetement.compter_par_categorie(session["utilisatrice_id"]),
        tailles=vetement.TAILLES,
    )


@bp.get("/garde-robe/vitrine")
def page_vitrine():
    return render_template(
        "vitrine.html", categories=vetement.CATEGORIES, tailles=vetement.TAILLES
    )


@bp.get("/api/vetements")
def api_vetements():
    lignes = vetement.lister(
        session["utilisatrice_id"],
        avant_id=request.args.get("avant", type=int),
        limite=TAILLE_PAGE + 1,
        recherche=request.args.get("q", "")[:100],
        categorie=request.args.get("categorie"),
        taille=request.args.get("taille"),
        mode=request.args.get("mode"),
        lieu=request.args.get("lieu", "")[:LONGUEUR_TITRE],
    )
    il_en_reste = len(lignes) > TAILLE_PAGE
    lignes = lignes[:TAILLE_PAGE]
    return jsonify({
        "vetements": [vers_json(ligne) for ligne in lignes],
        "suivant": lignes[-1]["id"] if il_en_reste else None,
    })


@bp.get("/garde-robe/ajouter")
def page_ajouter():
    compte = utilisatrice.trouver_par_id(session["utilisatrice_id"])
    return render_template(
        "ajouter_vetement.html",
        prive=bool(compte["prive"]),
        categories=vetement.CATEGORIES,
        tailles=vetement.TAILLES,
        longueur_titre=LONGUEUR_TITRE,
        longueur_description=LONGUEUR_DESCRIPTION,
    )


@bp.post("/api/vetements")
def creer_vetement():
    titre = texte_formulaire("titre", LONGUEUR_TITRE)
    lieu = texte_formulaire("lieu", LONGUEUR_TITRE)
    categorie = request.form.get("categorie")
    taille = request.form.get("taille")
    mode = request.form.get("mode")
    fichier = request.files.get("photo")
    octets = fichier.read() if fichier else b""
    erreur = None
    if not est_jpeg(octets):
        erreur = "Ajoute une photo du vêtement."
    elif not titre or not lieu:
        erreur = "Indique un titre et un lieu."
    elif categorie not in vetement.CATEGORIES:
        erreur = "Choisis le type de vêtement."
    elif taille not in vetement.TAILLES:
        erreur = "Choisis la taille."
    elif mode not in vetement.MODES:
        erreur = "Choisis entre prêt et don."
    if erreur:
        return jsonify({"erreur": erreur}), 400
    identifiant = vetement.creer(
        session["utilisatrice_id"], titre, categorie, taille, lieu, mode,
        texte_formulaire("description", LONGUEUR_DESCRIPTION) or None, ranger_photo(octets),
        lire_visibilite(request.form),
    )
    return jsonify({
        "id": identifiant,
        "adresse": url_for("garde_robe.page_vetement", identifiant=identifiant),
    }), 201


@bp.get("/garde-robe/<int:identifiant>")
def page_vetement(identifiant):
    moi = session["utilisatrice_id"]
    ligne = vetement.trouver(identifiant)
    en_cours = demande.en_cours(identifiant, moi)
    # Un prêt commencé reste accessible aux deux, même si l'amitié s'arrête entre-temps.
    if ligne is None or not (en_cours or vetement.est_visible(identifiant, moi)):
        return render_template("introuvable.html"), 404
    return render_template(
        "vetement.html",
        vetement=vers_json(ligne),
        visibilite=ligne["visibilite"],
        compte_prive=ligne["proprietaire_id"] == moi and bool(utilisatrice.trouver_par_id(moi)["prive"]),
        proprietaire_id=ligne["proprietaire_id"],
        initiales=initiales(ligne["proprietaire_nom"]),
        photo_proprietaire=adresse_photo(ligne["proprietaire_photo"]),
        demande=en_cours,
        aujourd_hui=date.today().isoformat(),
        longueur_message=LONGUEUR_MESSAGE,
    )


@bp.put("/api/vetements/<int:identifiant>/visibilite")
def changer_visibilite(identifiant):
    choix = lire_visibilite(request.get_json(silent=True), None)
    if choix is None:
        return jsonify({"erreur": "Choix inconnu."}), 400
    if not vetement.changer_visibilite(identifiant, session["utilisatrice_id"], choix):
        return jsonify({"erreur": "Vêtement introuvable."}), 404
    return jsonify({"visibilite": choix})


@bp.delete("/api/vetements/<int:identifiant>")
def supprimer_vetement(identifiant):
    ligne = vetement.trouver(identifiant)
    if ligne is None or not vetement.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "Vêtement introuvable."}), 404
    effacer_photo(ligne["photo"])
    return jsonify({"supprime": True})


@bp.post("/api/vetements/<int:identifiant>/vitrine")
def remettre_en_vitrine(identifiant):
    ligne = vetement.trouver(identifiant)
    if ligne is None or ligne["proprietaire_id"] != session["utilisatrice_id"]:
        return jsonify({"erreur": "Vêtement introuvable."}), 404
    demande.remettre_en_vitrine(identifiant)
    return jsonify({"disponible": True})


@bp.post("/api/vetements/<int:identifiant>/demandes")
def demander(identifiant):
    moi = session["utilisatrice_id"]
    ligne = vetement.trouver(identifiant)
    if ligne is None or not vetement.est_visible(identifiant, moi):
        return jsonify({"erreur": "Vêtement introuvable."}), 404
    if ligne["proprietaire_id"] == moi:
        return jsonify({"erreur": "Ce vêtement est à toi."}), 400
    if not ligne["disponible"]:
        return jsonify({"erreur": "Ce vêtement est déjà réservé."}), 409
    if demande.en_cours(identifiant, moi) is not None:
        return jsonify({"erreur": "Tu as déjà une demande en cours."}), 409
    if ligne["mode"] == "don":
        if not demande.shotgun(identifiant, moi):
            return jsonify({"erreur": "Trop tard, quelqu'une a été plus rapide !"}), 409
        return jsonify({"statut": "acceptee"}), 201
    donnees = request.get_json(silent=True)
    donnees = donnees if isinstance(donnees, dict) else {}
    try:
        jour = date.fromisoformat(str(donnees.get("date", "")))
    except ValueError:
        return jsonify({"erreur": "Indique la date souhaitée."}), 400
    if jour < date.today():
        return jsonify({"erreur": "Cette date est déjà passée."}), 400
    message = str(donnees.get("message") or "").strip()[:LONGUEUR_MESSAGE]
    demande.emprunter(identifiant, moi, jour.isoformat(), message or None)
    return jsonify({"statut": "en_attente"}), 201


@bp.get("/garde-robe/demandes")
def page_demandes():
    moi = session["utilisatrice_id"]
    recues, envoyees = demande.recues(moi), demande.envoyees(moi)
    demande.marquer_vues(moi)
    return render_template(
        "demandes.html",
        recues=recues,
        envoyees=envoyees,
        statuts=STATUTS,
        adresse_photo=adresse_photo,
        onglet="envoyees" if request.args.get("onglet") == "envoyees" else "recues",
    )


@bp.post("/api/demandes/<int:identifiant>/<action>")
def agir_sur_demande(identifiant, action):
    moi = session["utilisatrice_id"]
    ligne = demande.trouver(identifiant)
    if ligne is None or moi not in (ligne["proprietaire_id"], ligne["demandeuse_id"]):
        return jsonify({"erreur": "Demande introuvable."}), 404
    est_proprietaire = ligne["proprietaire_id"] == moi
    if action == "annuler" and not est_proprietaire and ligne["statut"] in ("en_attente", "acceptee"):
        demande.annuler(identifiant, ligne["vetement_id"], ligne["statut"] == "acceptee")
    elif action == "accepter" and est_proprietaire and ligne["statut"] == "en_attente":
        if not demande.accepter(identifiant, ligne["vetement_id"]):
            return jsonify({"erreur": "Ce vêtement est déjà prêté."}), 409
    elif action == "refuser" and est_proprietaire and ligne["statut"] == "en_attente":
        demande.refuser(identifiant)
    else:
        return jsonify({"erreur": "Action impossible sur cette demande."}), 409
    return jsonify({"statut": demande.trouver(identifiant)["statut"]})
