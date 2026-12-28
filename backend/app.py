from pathlib import Path

from flask import Flask

import config
import db
from routes import accueil, auth, commentaires, contact, profil

RACINE = Path(__file__).resolve().parent.parent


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
    app.register_blueprint(profil.bp)
    app.register_blueprint(contact.bp)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
