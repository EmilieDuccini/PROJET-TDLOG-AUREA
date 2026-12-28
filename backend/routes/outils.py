import re

from flask import url_for

COULEUR_VALIDE = re.compile(r"^#[0-9A-Fa-f]{6}$")
COULEUR_PAR_DEFAUT = "#6A1F5B"


def initiales(nom):
    return "".join(partie[0] for partie in nom.split()[:2]).upper()


def couleur_sure(valeur):
    if valeur and COULEUR_VALIDE.match(valeur):
        return valeur
    return COULEUR_PAR_DEFAUT


def adresse_photo(nom_fichier):
    return url_for("profil.photo", nom_fichier=nom_fichier) if nom_fichier else None
