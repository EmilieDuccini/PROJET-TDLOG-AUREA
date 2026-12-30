import re
import sqlite3

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from courriel import envoyer
from modeles import utilisatrice, verification

bp = Blueprint("auth", __name__)

DOMAINES = {
    "ENPC": ["enpc.fr"],
    "Centrale Paris": ["centralesupelec.fr", "student-cs.fr"],
    "Mines Paris": ["minesparis.psl.eu"],
    "ENSTA": ["ensta.fr", "ensta-paris.fr"],
    "ENSAE": ["ensae.fr"],
    "Polytechnique": ["polytechnique.edu"],
}
ECOLES = list(DOMAINES)
EMAIL_VALIDE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")


def email_de_l_ecole(email, ecole):
    domaine = email.split("@")[-1]
    return any(
        domaine == autorise or domaine.endswith("." + autorise)
        for autorise in DOMAINES[ecole]
    )


def envoyer_code(email, usage, **compte):
    """Envoie un nouveau code, sauf si le précédent vient de partir. Faux si le mail n'a pas pu partir."""
    if verification.secondes_a_attendre(email, usage):
        return True
    code = verification.creer(email, usage, **compte)
    pour = "créer ton compte" if usage == verification.INSCRIPTION else "changer ton mot de passe"
    parti = envoyer(
        email,
        "Ton code AURÉA",
        f"Bonjour,\n\nVoici ton code pour {pour} sur AURÉA : {code}\n\n"
        "Il est valable 10 minutes. Ne le donne à personne.\n"
        "Si tu n'as rien demandé, tu peux ignorer ce mail.\n\nL'équipe AURÉA",
    )
    if not parti:
        verification.supprimer(email, usage)
    return parti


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
    elif ecole in DOMAINES and not email_de_l_ecole(email, ecole):
        erreurs["email"] = "Utilisez l'adresse email de votre école"
    if len(mot_de_passe) < 8:
        erreurs["mot_de_passe"] = "Au moins 8 caractères"
    if not erreurs and utilisatrice.trouver_par_email(email):
        erreurs["email"] = "Un compte existe déjà avec cette adresse"
    if not erreurs:
        if verification.secondes_a_attendre(email, verification.INSCRIPTION):
            erreurs["general"] = "Un code vient déjà d'être envoyé à cette adresse. Réessayez un peu plus tard"
        elif not envoyer_code(
            email, verification.INSCRIPTION, nom=nom, ecole=ecole,
            mot_de_passe_hache=generate_password_hash(mot_de_passe),
        ):
            erreurs["general"] = "Le mail n'a pas pu partir. Réessayez dans quelques minutes"
    if erreurs:
        return afficher(
            "signup",
            erreurs=erreurs,
            valeurs={"nom": nom, "ecole": ecole, "email": email},
            code=400,
        )
    session.clear()
    session["verification"] = {"email": email, "usage": verification.INSCRIPTION}
    return redirect(url_for("auth.page_verification"))


@bp.get("/mot-de-passe-oublie")
def page_oubli():
    return render_template("oubli.html", erreur=None, email="")


@bp.post("/mot-de-passe-oublie")
def oubli():
    email = request.form.get("email", "").strip().lower()
    if not EMAIL_VALIDE.match(email):
        return render_template(
            "oubli.html", erreur="Cette adresse email ne semble pas valide", email=email
        ), 400
    # Même réponse qu'il y ait un compte ou non : on ne dit pas qui est inscrite.
    if utilisatrice.trouver_par_email(email):
        envoyer_code(email, verification.MOT_DE_PASSE)
    session.clear()
    session["verification"] = {"email": email, "usage": verification.MOT_DE_PASSE}
    return redirect(url_for("auth.page_verification"))


def afficher_verification(demande, erreur=None, info=None, code=200):
    page = render_template(
        "verification.html",
        email=demande["email"],
        oubli=demande["usage"] == verification.MOT_DE_PASSE,
        erreur=erreur,
        info=info,
    )
    return page, code


@bp.get("/verification")
def page_verification():
    demande = session.get("verification")
    if demande is None:
        return redirect(url_for("auth.page_connexion"))
    return afficher_verification(demande)


@bp.post("/verification")
def verifier_code():
    demande = session.get("verification")
    if demande is None:
        return redirect(url_for("auth.page_connexion"))
    email, usage = demande["email"], demande["usage"]
    mot_de_passe = request.form.get("mot_de_passe", "")
    if usage == verification.MOT_DE_PASSE and len(mot_de_passe) < 8:
        return afficher_verification(demande, "Le mot de passe doit faire au moins 8 caractères", code=400)
    code = "".join(request.form.get("code", "").split())
    ligne = verification.verifier(email, usage, code)
    if ligne is None:
        return afficher_verification(
            demande, "Code incorrect ou expiré. Après 5 erreurs, il faut en demander un nouveau", code=400
        )
    if usage == verification.MOT_DE_PASSE:
        utilisatrice.modifier_mot_de_passe(email, generate_password_hash(mot_de_passe))
        identifiant = utilisatrice.trouver_par_email(email)["id"]
    else:
        try:
            identifiant = utilisatrice.creer(
                ligne["nom"], ligne["ecole"], email, ligne["mot_de_passe_hache"]
            )
        except sqlite3.IntegrityError:
            session.clear()
            return redirect(url_for("auth.page_connexion"))
    verification.supprimer(email, usage)
    session.clear()
    session["utilisatrice_id"] = identifiant
    return redirect(url_for("accueil.page_accueil"))


@bp.post("/verification/renvoyer")
def renvoyer_code():
    demande = session.get("verification")
    if demande is None:
        return redirect(url_for("auth.page_connexion"))
    email, usage = demande["email"], demande["usage"]
    attente = "Si le mail n'arrive pas, regardez dans les spams et réessayez dans quelques minutes"
    if usage == verification.MOT_DE_PASSE:
        # Toujours le même message, pour ne pas révéler si l'adresse a un compte.
        if utilisatrice.trouver_par_email(email):
            envoyer_code(email, usage)
        return afficher_verification(demande, info=attente)
    ligne = verification.trouver(email, usage)
    if ligne is None:
        return redirect(url_for("auth.page_inscription"))
    if verification.secondes_a_attendre(email, usage):
        return afficher_verification(demande, info=attente)
    compte = {cle: ligne[cle] for cle in ("nom", "ecole", "mot_de_passe_hache")}
    if not envoyer_code(email, usage, **compte):
        return afficher_verification(demande, "Le mail n'a pas pu partir. Recommencez l'inscription", code=503)
    return afficher_verification(demande, info="Un nouveau code est parti")


@bp.get("/deconnexion")
def deconnexion():
    session.clear()
    return redirect(url_for("auth.page_connexion"))
