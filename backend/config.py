import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def charger_env(fichier):
    """Lit les lignes NOM=valeur de backend/.env, s'il existe."""
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
        nom, egal, valeur = ligne.partition("=")
        if egal and not nom.strip().startswith("#"):
            os.environ.setdefault(nom.strip(), valeur.strip().strip("\"'"))


charger_env(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer")
DATABASE = os.environ.get("DATABASE", str(BASE_DIR / "aurea.db"))
UPLOADS = os.environ.get("UPLOADS", str(BASE_DIR / "uploads"))
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # taille maximale d'une requête, donc d'une photo
SESSION_COOKIE_SAMESITE = "Lax"
MAIL_ADRESSE = os.environ.get("MAIL_ADRESSE", "")
MAIL_MOT_DE_PASSE = os.environ.get("MAIL_MOT_DE_PASSE", "")
MAIL_SERVEUR = os.environ.get("MAIL_SERVEUR", "smtp.gmail.com")
MAIL_PORT = int(os.environ.get("MAIL_PORT", "465"))
