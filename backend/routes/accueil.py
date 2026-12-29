from datetime import date, datetime

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import (
    commentaire, entraide as entraides, evenement as evenements, post, utilisatrice, visibilite,
)
from routes import residence
from routes.auth import ECOLES
from routes.commentaires import vers_json as reponse_vers_json
from routes.contacts import decrire
from routes.outils import (
    adresse_photo, couleur_sure, effacer_photo, est_jpeg, exiger_connexion, initiales,
    lire_visibilite, ranger_photo, texte_formulaire,
)

bp = Blueprint("accueil", __name__)

TAILLE_PAGE = 5
NOUVELLES = 2
PHOTOS_MAX = 10
TAILLE_MAX_PHOTOS = 20 * 1024 * 1024  # pour toutes les photos d'une publication ensemble
LONGUEUR_POST = 500
LONGUEUR_TITRE = 80
TYPES = ("classique", "evenement", "entraide")
MENTIONS_MAX = 10


def est_connectee():
    return session.get("utilisatrice_id") is not None


def ecole_promo(ligne):
    if ligne["auteur_promo"]:
        return f"{ligne['auteur_ecole']} · promo {ligne['auteur_promo']}"
    return ligne["auteur_ecole"]


def identite(ligne, devoilee=False):
    if ligne["anonyme"] and not devoilee:
        return {
            "auteur_id": None,
            "auteur": "Anonyme",
            "profil": None,
            "initiales": "?",
            "photo_profil": None,
            "ecole": "",
        }
    return {
        "auteur_id": ligne["auteur_id"],
        "auteur": ligne["auteur_nom"],
        "profil": url_for("profil.page_profil_autre", identifiant=ligne["auteur_id"]),
        "initiales": initiales(ligne["auteur_nom"]),
        "photo_profil": adresse_photo(ligne["auteur_photo"]),
        "ecole": ecole_promo(ligne),
    }


def contact(ligne):
    """Qui elle est et où la joindre, une fois qu'elle a dit oui à mon aide."""
    if not ligne["aide_acceptee"]:
        return None
    aide = entraides.trouver_mon_aide(ligne["id"], session["utilisatrice_id"])
    return {
        **identite(ligne, devoilee=True),
        "moyen": decrire(aide["reponse_type"], aide["reponse_valeur"]),
    }


def details(ligne):
    if ligne["type"] == "evenement":
        return {"evenement": {
            "titre": ligne["titre"],
            "lieu": ligne["lieu"],
            "date": ligne["date_evenement"],
            "officiel": bool(ligne["officiel"]),
            "organisateur": ligne["organisateur"],
            "avec_bouton": bool(ligne["avec_bouton"]),
            "participantes": ligne["nb_participantes"],
            "participe": bool(ligne["participe"]),
            **evenements.etat_seule(ligne["id"], session.get("utilisatrice_id")),
            "amies": [
                amie["nom"].split()[0]
                for amie in evenements.lister_amies(ligne["id"], session.get("utilisatrice_id"))
            ],
        }}
    if ligne["type"] == "entraide":
        return {"entraide": {
            "titre": ligne["titre"],
            "lieu": ligne["lieu"],
            "date_besoin": ligne["date_besoin"],
            "besoin": ligne["besoin"],
            "resolue": bool(ligne["resolue"]),
            "aides": ligne["nb_aides"] if ligne["auteur_id"] == session.get("utilisatrice_id") else None,
            "aidee_par_moi": bool(ligne["aidee_par_moi"]),
            "contact": contact(ligne),
        }}
    return {}


def vers_json(ligne):
    a_moi = ligne["auteur_id"] == session.get("utilisatrice_id")
    return {
        "id": ligne["id"],
        "type": ligne["type"],
        "anonyme": bool(ligne["anonyme"]),
        "reservee": bool(ligne["reservee"]),
        "a_moi": a_moi,
        # Le réglage lui-même ne regarde que l'autrice.
        "visibilite": ligne["visibilite"] if a_moi else None,
        **identite(ligne),
        "adresse": url_for("accueil.page_publication", identifiant=ligne["id"]),
        "contenu": ligne["contenu"],
        "mentions": [
            {"nom": m["nom"], "profil": url_for("profil.page_profil_autre", identifiant=m["id"])}
            for m in post.lister_mentions(ligne["id"])
        ],
        "avec_photo": bool(ligne["avec_photo"]),
        "photos": [adresse_photo(fichier) for fichier in post.lister_photos(ligne["id"])],
        "couleur_photo": couleur_sure(ligne["couleur_photo"]),
        "likes": ligne["nb_likes"],
        "aime_par_moi": bool(ligne["aime_par_moi"]),
        "enregistre_par_moi": bool(ligne["enregistre_par_moi"]),
        "commentaires": ligne["nb_commentaires"],
        "date": ligne["date_creation"],
        **details(ligne),
    }


@bp.get("/")
@bp.get("/accueil")
def page_accueil():
    vers_connexion = exiger_connexion()
    if vers_connexion is not None:
        return vers_connexion
    moi = session["utilisatrice_id"]
    a_aider = entraides.trouver_a_aider(moi)
    return render_template(
        "accueil.html",
        **residence.sections(moi),
        demande=vers_json(a_aider) if a_aider else None,
        campus=ECOLES,
        mon_campus=utilisatrice.trouver_par_id(moi)["ecole"],
    )


@bp.get("/fil")
def page_fil():
    if not est_connectee():
        return redirect(url_for("auth.page_connexion"))
    return render_template("fil.html")


@bp.get("/publication/<int:identifiant>")
def page_publication(identifiant):
    if not est_connectee():
        return redirect(url_for("auth.page_connexion"))
    if not post.est_visible(identifiant, session["utilisatrice_id"]):
        return render_template("introuvable.html"), 404
    return render_template("publication.html", identifiant=identifiant)


@bp.get("/publier")
def page_publier():
    compte = utilisatrice.trouver_par_id(session.get("utilisatrice_id"))
    if compte is None:
        return redirect(url_for("auth.page_connexion"))
    type_post = request.args.get("type", "classique")
    return render_template(
        "publier.html",
        type_post=type_post if type_post in TYPES else "classique",
        officielle=bool(compte["officielle"]),
        nom=compte["nom"],
        longueur_max=LONGUEUR_POST,
        longueur_titre=LONGUEUR_TITRE,
        photos_max=PHOTOS_MAX,
        aujourd_hui=date.today().isoformat(),
        adresse=url_for("accueil.creer_post"),
    )


def lire_evenement(compte):
    titre, lieu = texte_formulaire("titre", LONGUEUR_TITRE), texte_formulaire("lieu", LONGUEUR_TITRE)
    try:
        quand = datetime.fromisoformat(request.form.get("date", "")).replace(tzinfo=None)
    except ValueError:
        return None, "Indique la date et l'heure."
    if not titre or not lieu:
        return None, "Indique un titre et un lieu."
    if quand < datetime.now():
        return None, "Cette date est déjà passée."
    officiel = request.form.get("officiel") == "1"
    if officiel and not compte["officielle"]:
        return None, "Seuls les comptes officiels peuvent annoncer une soirée officielle."
    return {
        "titre": titre,
        "lieu": lieu,
        "date_evenement": quand.strftime("%Y-%m-%d %H:%M"),
        "officiel": int(officiel),
        "organisateur": compte["nom"] if officiel else None,
        "avec_bouton": int(officiel or request.form.get("avec_bouton") == "1"),
    }, None


def lire_entraide():
    titre = texte_formulaire("titre", LONGUEUR_TITRE)
    if not titre:
        return None, "Indique ce dont tu as besoin."
    besoin_le = request.form.get("date", "").strip()
    if besoin_le:
        try:
            jour = date.fromisoformat(besoin_le)
        except ValueError:
            return None, "Cette date n'est pas valide."
        if jour < date.today():
            return None, "Cette date est déjà passée."
    return {
        "titre": titre,
        "lieu": texte_formulaire("lieu", LONGUEUR_TITRE) or None,
        "date_besoin": besoin_le or None,
    }, None


def lire_mentions(contenu):
    identifiants = {
        int(valeur) for valeur in request.form.get("mentions", "").split(",") if valeur.isdecimal()
    }
    comptes = [utilisatrice.trouver_par_id(i) for i in sorted(identifiants)[:MENTIONS_MAX]]
    return [c["id"] for c in comptes if c is not None and f"@{c['nom']}" in contenu]


@bp.post("/api/posts")
def creer_post():
    # Le reste du site garde la limite de config.py, prévue pour une seule photo.
    request.max_content_length = TAILLE_MAX_PHOTOS
    compte = utilisatrice.trouver_par_id(session.get("utilisatrice_id"))
    if compte is None:
        return jsonify({"erreur": "non connectee"}), 401
    type_post = request.form.get("type", "classique")
    if type_post not in TYPES:
        return jsonify({"erreur": "Type de publication inconnu."}), 400
    contenu = texte_formulaire("contenu", LONGUEUR_POST)
    # Le formulaire envoie un champ « photo » par image, dans l'ordre choisi.
    photos = [octets for octets in (f.read() for f in request.files.getlist("photo")) if octets]
    if len(photos) > PHOTOS_MAX:
        return jsonify({"erreur": f"{PHOTOS_MAX} photos maximum."}), 400
    if not all(est_jpeg(octets) for octets in photos):
        return jsonify({"erreur": "Les photos doivent être des images JPEG."}), 400
    evenement = entraide = erreur = None
    if type_post == "evenement":
        evenement, erreur = lire_evenement(compte)
    elif type_post == "entraide":
        entraide, erreur = lire_entraide()
    elif not contenu and not photos:
        erreur = "Ajoute un texte ou une photo."
    if erreur:
        return jsonify({"erreur": erreur}), 400
    anonyme = type_post != "evenement" and request.form.get("anonyme") == "1"
    toujours_publique = type_post != "classique" or anonyme or compte["officielle"]
    nouveau = post.creer(
        compte["id"],
        contenu,
        photos=[ranger_photo(octets) for octets in photos],
        anonyme=anonyme,
        evenement=evenement,
        entraide=entraide,
        mentions=() if anonyme else lire_mentions(contenu),
        visibilite=visibilite.TOUTES if toujours_publique else lire_visibilite(request.form),
    )
    return jsonify({"id": nouveau}), 201


@bp.get("/api/posts")
def api_posts():
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    avant = request.args.get("avant", type=int)
    type_post = request.args.get("type")
    if type_post not in TYPES:
        type_post = None
    lignes = post.lister(
        session["utilisatrice_id"], avant, TAILLE_PAGE + 1, type_post,
        amies_seulement=request.args.get("amies") == "1",
    )
    il_en_reste = len(lignes) > TAILLE_PAGE
    lignes = lignes[:TAILLE_PAGE]
    return jsonify({
        "posts": [vers_json(ligne) for ligne in lignes],
        "suivant": lignes[-1]["id"] if il_en_reste else None,
    })


@bp.get("/api/accueil/nouvelles")
def api_nouvelles():
    """Les dernières publications des autres, chacune avec sa dernière réponse, pour l'accueil."""
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    lignes = post.lister(
        session["utilisatrice_id"], limite=NOUVELLES, type_post="classique",
        amies_seulement=request.args.get("amies") == "1", sans_les_miennes=True,
    )
    nouvelles = []
    for ligne in lignes:
        reponse = commentaire.dernier(ligne["id"])
        nouvelles.append({
            **vers_json(ligne), "derniere_reponse": reponse_vers_json(reponse) if reponse else None,
        })
    return jsonify({"posts": nouvelles})


@bp.get("/api/posts/<int:identifiant>")
def api_post(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    if ligne is None:
        return jsonify({"erreur": "publication introuvable"}), 404
    return jsonify(vers_json(ligne))


@bp.put("/api/posts/<int:identifiant>/visibilite")
def changer_visibilite(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    choix = lire_visibilite(request.get_json(silent=True), None)
    if choix is None:
        return jsonify({"erreur": "Choix inconnu."}), 400
    if not post.changer_visibilite(identifiant, session["utilisatrice_id"], choix):
        return jsonify({"erreur": "Cette publication reste toujours publique."}), 404
    ligne = post.trouver(session["utilisatrice_id"], identifiant)
    return jsonify({"visibilite": ligne["visibilite"], "reservee": bool(ligne["reservee"])})


@bp.post("/api/posts/<int:identifiant>/supprimer")
def supprimer_post(identifiant):
    if not est_connectee():
        return jsonify({"erreur": "non connectee"}), 401
    photos = post.lister_photos(identifiant)
    if not post.supprimer(identifiant, session["utilisatrice_id"]):
        return jsonify({"erreur": "publication introuvable"}), 404
    for photo in photos:
        if not post.photo_encore_utilisee(photo):
            effacer_photo(photo)
    return jsonify({"supprime": True})


@bp.route("/api/posts/<int:identifiant>/aime", methods=["PUT", "DELETE"])
def aimer_post(identifiant):
    lectrice = session.get("utilisatrice_id")
    if lectrice is None or utilisatrice.trouver_par_id(lectrice) is None:
        return jsonify({"erreur": "non connectee"}), 401
    if not post.est_visible(identifiant, lectrice):
        return jsonify({"erreur": "publication introuvable"}), 404
    aime = request.method == "PUT"
    if aime:
        post.aimer(identifiant, lectrice)
    else:
        post.ne_plus_aimer(identifiant, lectrice)
    return jsonify({"aime_par_moi": aime, "likes": post.compter_likes(identifiant)})


@bp.route("/api/posts/<int:identifiant>/sauvegarde", methods=["PUT", "DELETE"])
def enregistrer_post(identifiant):
    lectrice = session.get("utilisatrice_id")
    if lectrice is None or utilisatrice.trouver_par_id(lectrice) is None:
        return jsonify({"erreur": "non connectee"}), 401
    if not post.est_visible(identifiant, lectrice):
        return jsonify({"erreur": "publication introuvable"}), 404
    enregistre = request.method == "PUT"
    if enregistre:
        post.enregistrer(identifiant, lectrice)
    else:
        post.ne_plus_enregistrer(identifiant, lectrice)
    return jsonify({"enregistre_par_moi": enregistre})
