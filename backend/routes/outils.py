import re
from pathlib import Path
from uuid import uuid4

from flask import current_app, jsonify, redirect, request, session, url_for

from modeles import utilisatrice, visibilite

COULEUR_VALIDE = re.compile(r"^#[0-9A-Fa-f]{6}$")
COULEUR_PAR_DEFAUT = "#5E2D84"


def initiales(nom):
    return "".join(partie[0] for partie in nom.split()[:2]).upper()


def couleur_sure(valeur):
    if valeur and COULEUR_VALIDE.match(valeur):
        return valeur
    return COULEUR_PAR_DEFAUT


def adresse_photo(nom_fichier):
    return url_for("profil.photo", nom_fichier=nom_fichier) if nom_fichier else None


DEBUT_JPEG = b"\xff\xd8\xff"


def est_jpeg(contenu):
    return contenu.startswith(DEBUT_JPEG)


def ranger_photo(contenu):
    dossier = Path(current_app.config["UPLOADS"])
    dossier.mkdir(parents=True, exist_ok=True)
    nom_fichier = f"{uuid4().hex}.jpg"
    (dossier / nom_fichier).write_bytes(contenu)
    return nom_fichier


def effacer_photo(nom_fichier):
    if nom_fichier:
        (Path(current_app.config["UPLOADS"]) / nom_fichier).unlink(missing_ok=True)


def telephone_valide(texte):
    chiffres = "".join(lettre for lettre in texte if lettre not in " .-()")
    numero = chiffres.removeprefix("+")
    if numero.isascii() and numero.isdecimal() and 8 <= len(numero) <= 15:
        return chiffres
    return None


def texte_formulaire(nom, longueur):
    return request.form.get(nom, "").replace("\r\n", "\n").strip()[:longueur]


def lire_visibilite(donnees, defaut=visibilite.TOUTES):
    choix = donnees.get("visibilite") if hasattr(donnees, "get") else None
    return choix if choix in visibilite.CHOIX else defaut


def exiger_connexion():
    identifiant = session.get("utilisatrice_id")
    if identifiant is not None and utilisatrice.trouver_par_id(identifiant) is not None:
        return None
    session.clear()
    if request.path.startswith("/api/"):
        return jsonify({"erreur": "non connectee"}), 401
    return redirect(url_for("auth.page_connexion"))
