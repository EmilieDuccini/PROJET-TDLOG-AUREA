from flask import Blueprint, redirect, render_template, request, session, url_for

from modeles import post, utilisatrice
from routes.outils import couleur_sure, initiales

bp = Blueprint("profil", __name__)

LONGUEUR_DESCRIPTION = 300


@bp.get("/profil")
def page_profil():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None:
        return redirect(url_for("auth.page_connexion"))
    compte = utilisatrice.trouver_par_id(identifiant)
    if compte is None:
        session.clear()
        return redirect(url_for("auth.page_connexion"))
    publications = [
        {
            "avec_photo": bool(ligne["avec_photo"]),
            "couleur": couleur_sure(ligne["couleur_photo"]),
            "contenu": ligne["contenu"],
        }
        for ligne in post.lister_par_auteur(identifiant)
    ]
    ecole = compte["ecole"]
    if compte["promo"]:
        ecole = f"{ecole} · promo {compte['promo']}"
    return render_template(
        "profil.html",
        nom=compte["nom"],
        email=compte["email"],
        ecole=ecole,
        description=compte["description"],
        longueur_max=LONGUEUR_DESCRIPTION,
        initiales=initiales(compte["nom"]),
        publications=publications,
        nb_publications=post.compter_par_auteur(identifiant),
    )


@bp.post("/profil/description")
def enregistrer_description():
    identifiant = session.get("utilisatrice_id")
    if identifiant is None:
        return redirect(url_for("auth.page_connexion"))
    texte = request.form.get("description", "").replace("\r\n", "\n").strip()
    utilisatrice.modifier_description(identifiant, texte[:LONGUEUR_DESCRIPTION] or None)
    return redirect(url_for("profil.page_profil"))
