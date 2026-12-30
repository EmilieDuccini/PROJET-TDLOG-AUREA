from db import get_db


def trouver_par_email(email):
    return get_db().execute(
        "SELECT * FROM utilisatrice WHERE email = ?", (email,)
    ).fetchone()


def trouver_par_id(identifiant):
    return get_db().execute(
        "SELECT * FROM utilisatrice WHERE id = ?", (identifiant,)
    ).fetchone()


def creer(nom, ecole, email, mot_de_passe_hache, promo=None, description=None):
    connexion = get_db()
    curseur = connexion.execute(
        "INSERT INTO utilisatrice (nom, ecole, promo, description, email, mot_de_passe_hache) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (nom, ecole, promo, description, email, mot_de_passe_hache),
    )
    connexion.commit()
    return curseur.lastrowid


def completer_description(email, description):
    connexion = get_db()
    connexion.execute(
        "UPDATE utilisatrice SET description = ? WHERE email = ? AND description IS NULL",
        (description, email),
    )
    connexion.commit()


def modifier(identifiant, description, promo, telephone):
    connexion = get_db()
    connexion.execute(
        "UPDATE utilisatrice SET description = ?, promo = ?, telephone = ? WHERE id = ?",
        (description, promo, telephone, identifiant),
    )
    connexion.commit()


def modifier_photo(identifiant, photo):
    connexion = get_db()
    connexion.execute(
        "UPDATE utilisatrice SET photo = ? WHERE id = ?", (photo, identifiant)
    )
    connexion.commit()


def officialiser(email):
    connexion = get_db()
    curseur = connexion.execute(
        "UPDATE utilisatrice SET officielle = 1 WHERE email = ?", (email,)
    )
    connexion.commit()
    return curseur.rowcount > 0


def modifier_mot_de_passe(email, mot_de_passe_hache):
    connexion = get_db()
    connexion.execute(
        "UPDATE utilisatrice SET mot_de_passe_hache = ? WHERE email = ?", (mot_de_passe_hache, email)
    )
    connexion.commit()
