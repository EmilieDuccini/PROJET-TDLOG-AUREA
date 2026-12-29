from pathlib import Path

import click
from flask import Flask, session

import config
import db
from modeles import amitie, demande, entraide as aides, utilisatrice
from routes import (
    accueil, auth, commentaires, contact, contacts, entraide, evenements, garde_robe, interets, moderation,
    notifications, profil, recherche, rencontres,
)

RACINE = Path(__file__).resolve().parent.parent


def compter_notifications():
    """Les pastilles du menu, et le point doré de la cloche : allumé seulement si une fille attend."""
    identifiant = session.get("utilisatrice_id")
    if identifiant is None:
        return {
            "nouvelles_garde_robe": 0, "nouvelles_entraide": 0, "nouvelles_rencontres": 0,
            "on_t_attend": False,
        }
    nouvelles_entraide = aides.compter_nouvelles(identifiant)
    nouvelles_rencontres = amitie.compter_nouvelles(identifiant)
    return {
        "nouvelles_garde_robe": demande.compter_nouvelles(identifiant),
        "nouvelles_entraide": nouvelles_entraide,
        "nouvelles_rencontres": nouvelles_rencontres,
        "on_t_attend": bool(nouvelles_entraide or nouvelles_rencontres)
        or demande.attend_quelque_chose(identifiant),
    }


def proteger_reponse(reponse):
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    return reponse


@click.command("officialiser")
@click.argument("email")
def officialiser(email):
    if utilisatrice.officialiser(email.strip().lower()):
        click.echo(f"{email} est maintenant un compte officiel.")
    else:
        click.echo(f"Aucun compte avec l'adresse {email}.")


def create_app():
    app = Flask(
        __name__,
        template_folder=str(RACINE / "frontend" / "templates"),
        static_folder=str(RACINE / "frontend" / "src"),
        static_url_path="/static",
    )
    app.config.from_object(config)
    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(accueil.bp)
    app.register_blueprint(commentaires.bp)
    app.register_blueprint(moderation.bp)
    app.register_blueprint(profil.bp)
    app.register_blueprint(contact.bp)
    app.register_blueprint(evenements.bp)
    app.register_blueprint(entraide.bp)
    app.register_blueprint(garde_robe.bp)
    app.register_blueprint(recherche.bp)
    app.register_blueprint(interets.bp)
    app.register_blueprint(contacts.bp)
    app.register_blueprint(rencontres.bp)
    app.register_blueprint(notifications.bp)
    app.context_processor(compter_notifications)
    app.after_request(proteger_reponse)
    app.cli.add_command(officialiser)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
