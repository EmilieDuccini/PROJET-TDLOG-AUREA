"""Depuis backend/ : .venv/bin/python -m demo ajouter | photos | reinitialiser | supprimer"""
import argparse

from flask import current_app

from app import create_app
from demo.installation import ajouter, completer, supprimer


def reinitialiser():
    supprimer()
    ajouter()


COMMANDES = {"ajouter": ajouter, "photos": completer, "reinitialiser": reinitialiser, "supprimer": supprimer}

if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(prog="python -m demo", description="Les profils de test d'AURÉA.")
    analyseur.add_argument("commande", choices=COMMANDES)
    commande = analyseur.parse_args().commande
    with create_app().app_context():
        print(f"Base : {current_app.config['DATABASE']}")
        COMMANDES[commande]()
