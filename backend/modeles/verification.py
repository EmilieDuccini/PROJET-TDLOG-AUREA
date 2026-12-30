"""Codes à 6 chiffres envoyés par mail, pour s'inscrire ou changer un mot de passe oublié.

Le code est haché, comme un mot de passe. Une inscription en attente garde ici le nom, l'école
et le mot de passe haché : le compte n'est créé qu'une fois le bon code saisi.
"""
import secrets
from datetime import datetime, timedelta, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

INSCRIPTION = "inscription"
MOT_DE_PASSE = "mot_de_passe"

ESSAIS_MAX = 5
DUREE = timedelta(minutes=10)
ATTENTE = timedelta(minutes=1)
ATTENTE_APRES_BLOCAGE = timedelta(minutes=15)


def maintenant():
    return datetime.now(timezone.utc)


def trouver(email, usage):
    return get_db().execute(
        "SELECT * FROM verification WHERE email = ? AND usage = ?", (email, usage)
    ).fetchone()


def secondes_a_attendre(email, usage):
    """Avant de pouvoir envoyer un nouveau code. Plus long après trop d'erreurs."""
    ligne = trouver(email, usage)
    if ligne is None:
        return 0
    attente = ATTENTE_APRES_BLOCAGE if ligne["essais"] >= ESSAIS_MAX else ATTENTE
    reste = datetime.fromisoformat(ligne["envoye_le"]) + attente - maintenant()
    return max(0, int(reste.total_seconds()))


def creer(email, usage, nom=None, ecole=None, mot_de_passe_hache=None):
    """Remplace le code précédent et renvoie le nouveau, à envoyer par mail."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    connexion = get_db()
    connexion.execute(
        "INSERT OR REPLACE INTO verification "
        "(email, usage, code_hache, envoye_le, nom, ecole, mot_de_passe_hache) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (email, usage, generate_password_hash(code), maintenant().isoformat(),
         nom, ecole, mot_de_passe_hache),
    )
    connexion.commit()
    return code


def verifier(email, usage, code):
    """La ligne si le code est bon, sinon None. Chaque erreur compte."""
    ligne = trouver(email, usage)
    if ligne is None or ligne["essais"] >= ESSAIS_MAX:
        return None
    if maintenant() > datetime.fromisoformat(ligne["envoye_le"]) + DUREE:
        return None
    connexion = get_db()
    # L'essai est compté avant de comparer : deux envois en même temps ne donnent pas un essai de plus.
    curseur = connexion.execute(
        "UPDATE verification SET essais = essais + 1 WHERE email = ? AND usage = ? AND essais < ?",
        (email, usage, ESSAIS_MAX),
    )
    connexion.commit()
    if curseur.rowcount == 0 or not check_password_hash(ligne["code_hache"], code):
        return None
    return ligne


def supprimer(email, usage):
    connexion = get_db()
    connexion.execute("DELETE FROM verification WHERE email = ? AND usage = ?", (email, usage))
    connexion.commit()
