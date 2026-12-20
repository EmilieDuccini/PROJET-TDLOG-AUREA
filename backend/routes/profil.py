from flask import Blueprint, redirect, render_template, session, url_for

from modeles import post, utilisatrice
from routes.outils import couleur_sure, initiales

bp = Blueprint("profil", __name__)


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
        initiales=initiales(compte["nom"]),
        publications=publications,
        nb_publications=post.compter_par_auteur(identifiant),
    )
