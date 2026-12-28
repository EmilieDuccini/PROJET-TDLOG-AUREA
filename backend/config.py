import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SECRET_KEY = os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer")
DATABASE = os.environ.get("DATABASE", str(BASE_DIR / "aurea.db"))
UPLOADS = os.environ.get("UPLOADS", str(BASE_DIR / "uploads"))
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # taille maximale d'une requête, donc d'une photo
SESSION_COOKIE_SAMESITE = "Lax"
