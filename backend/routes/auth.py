import re
import sqlite3

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from modeles import utilisatrice

bp = Blueprint("auth", __name__)

ECOLES = ["ENPC", "Centrale Paris", "Mines Paris", "ENSTA", "ENSAE", "Polytechnique"]
EMAIL_VALIDE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")


def afficher(mode, erreurs=None, valeurs=None, code=200):
    page = render_template(
        "connexion.html",
        mode=mode,
        ecoles=ECOLES,
        erreurs=erreurs or {},
        valeurs=valeurs or {},
    )
    return page, code


@bp.get("/connexion")
def page_connexion():
    if "utilisatrice_id" in session:
        return redirect(url_for("accueil.page_accueil"))
    return afficher("login")


@bp.get("/inscription")
def page_inscription():
    if "utilisatrice_id" in session:
        return redirect(url_for("accueil.page_accueil"))
    return afficher("signup")


@bp.post("/connexion")
def connexion():
    email = request.form.get("email", "").strip().lower()
    mot_de_passe = request.form.get("mot_de_passe", "")
    compte = utilisatrice.trouver_par_email(email)
    if compte is None or not check_password_hash(compte["mot_de_passe_hache"], mot_de_passe):
        return afficher(
            "login",
            erreurs={"general": "Email ou mot de passe incorrect"},
            valeurs={"email": email},
            code=401,
        )
    session.clear()
    session["utilisatrice_id"] = compte["id"]
    return redirect(url_for("accueil.page_accueil"))


@bp.post("/inscription")
def inscription():
    nom = request.form.get("nom", "").strip()
    ecole = request.form.get("ecole", "")
    email = request.form.get("email", "").strip().lower()
    mot_de_passe = request.form.get("mot_de_passe", "")
    erreurs = {}
    if len(nom) < 2:
        erreurs["nom"] = "Entrez votre prénom et votre nom"
    if ecole not in ECOLES:
        erreurs["ecole"] = "Choisissez votre école"
    if not EMAIL_VALIDE.match(email):
        erreurs["email"] = "Cette adresse email ne semble pas valide"
    if len(mot_de_passe) < 8:
        erreurs["mot_de_passe"] = "Au moins 8 caractères"
    identifiant = None
    if not erreurs:
        try:
            identifiant = utilisatrice.creer(
                nom, ecole, email, generate_password_hash(mot_de_passe)
            )
        except sqlite3.IntegrityError:
            erreurs["email"] = "Un compte existe déjà avec cette adresse"
    if erreurs:
        return afficher(
            "signup",
            erreurs=erreurs,
            valeurs={"nom": nom, "ecole": ecole, "email": email},
            code=400,
        )
    session.clear()
    session["utilisatrice_id"] = identifiant
    return redirect(url_for("accueil.page_accueil"))


@bp.get("/deconnexion")
def deconnexion():
    session.clear()
    return redirect(url_for("auth.page_connexion"))
