from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from modeles import interet
from modeles.catalogue import QUESTIONS
from routes.outils import exiger_connexion

bp = Blueprint("interets", __name__)
bp.before_request(exiger_connexion)

LIBRES_MAX = 10
LONGUEUR_LIBRE = 60


def resume(gouts):
    return [
        {"code": categorie, "titre": QUESTIONS[categorie]["titre"],
         "icone": QUESTIONS[categorie]["icone"], "gouts": lignes}
        for categorie, lignes in gouts.items() if lignes
    ]


@bp.get("/rencontres")
def page_rencontres():
    moi = session["utilisatrice_id"]
    vues = interet.questions_vues(moi)
    if not vues:
        return redirect(url_for("interets.page_questions"))
    return render_template(
        "rencontres.html",
        interets=resume(interet.lister_gouts(moi)),
        restantes=len(QUESTIONS.keys() - vues.keys()),
    )


@bp.get("/interets")
def page_questions():
    moi = session["utilisatrice_id"]
    seule = request.args.get("question")
    if seule not in QUESTIONS:
        seule = None
    choix = interet.lister_choix()
    gouts = interet.lister_gouts(moi)
    vues = interet.questions_vues(moi)
    codes = [seule] if seule else list(QUESTIONS)
    restantes = [rang for rang, code in enumerate(codes) if code not in vues]
    questions = [
        {
            "code": code,
            "question": QUESTIONS[code]["question"],
            "icone": QUESTIONS[code]["icone"],
            "libre": QUESTIONS[code]["libre"],
            "exemple": QUESTIONS[code]["exemple"],
            "options": choix[code],
            "choix": [ligne["nom"] for ligne in gouts[code] if ligne["propose"]],
            "libres": [ligne["nom"] for ligne in gouts[code] if not ligne["propose"]],
            "importance": vues.get(code),
        }
        for code in codes
    ]
    return render_template(
        "interets.html",
        questions=questions,
        depart=restantes[0] if restantes else 0,
        seule=seule is not None,
        premiere_fois=not vues,
        longueur_libre=LONGUEUR_LIBRE,
        libres_max=LIBRES_MAX,
    )


def lire_textes(valeur):
    if not isinstance(valeur, list):
        return []
    propres = [" ".join(texte.split())[:LONGUEUR_LIBRE] for texte in valeur if isinstance(texte, str)]
    return [texte for texte in propres if texte]


@bp.put("/api/interets/<categorie>")
def repondre(categorie):
    if categorie not in QUESTIONS:
        return jsonify({"erreur": "Question inconnue."}), 404
    donnees = request.get_json(silent=True)
    if not isinstance(donnees, dict):
        return jsonify({"erreur": "Réponse illisible."}), 400
    connus = set(interet.lister_choix()[categorie])
    choix = [nom for nom in lire_textes(donnees.get("choix")) if nom in connus]
    libres = lire_textes(donnees.get("libres"))[:LIBRES_MAX]
    importance = donnees.get("importance")
    if type(importance) is not int or not 1 <= importance <= 10 or not (choix or libres):
        importance = None
    interet.repondre(session["utilisatrice_id"], categorie, choix, libres, importance)
    return jsonify({"enregistre": True})


@bp.post("/api/interets/passer")
def tout_passer():
    interet.tout_passer(session["utilisatrice_id"])
    return jsonify({"passe": True})
