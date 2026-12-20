import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SECRET_KEY = os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer")
DATABASE = os.environ.get("DATABASE", str(BASE_DIR / "aurea.db"))
