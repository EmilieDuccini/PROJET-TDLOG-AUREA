from db import get_db

# L'ordre du dictionnaire est celui du menu « Ajouter un contact ».
TYPES = {
    "telephone": {"libelle": "Téléphone", "icone": "phone", "exemple": "06 12 34 56 78"},
    "instagram": {"libelle": "Instagram", "icone": "brand-instagram", "exemple": "camille.rx"},
    "snapchat": {"libelle": "Snapchat", "icone": "brand-snapchat", "exemple": "camille-rx"},
    "whatsapp": {"libelle": "WhatsApp", "icone": "brand-whatsapp", "exemple": "06 12 34 56 78"},
    "email": {"libelle": "Mail", "icone": "mail", "exemple": "camille@exemple.fr"},
    "messenger": {"libelle": "Messenger", "icone": "brand-messenger", "exemple": "camille.roux"},
    "telegram": {"libelle": "Telegram", "icone": "brand-telegram", "exemple": "camille_rx"},
    "discord": {"libelle": "Discord", "icone": "brand-discord", "exemple": "camille.rx"},
    "linkedin": {"libelle": "LinkedIn", "icone": "brand-linkedin", "exemple": "linkedin.com/in/camille-roux"},
    "autre": {"libelle": "Autre", "icone": "link", "exemple": "Ce que tu veux"},
}

# Un numéro ne se change pas comme un pseudo : par défaut, il est réservé aux amies.
RESERVES_PAR_DEFAUT = ("telephone", "whatsapp")


def visibilite_par_defaut(type_contact):
    return "amies" if type_contact in RESERVES_PAR_DEFAUT else "toutes"


def lister(utilisatrice_id):
    return get_db().execute(
        "SELECT id, type, valeur, visibilite FROM contact WHERE utilisatrice_id = ? ORDER BY id",
        (utilisatrice_id,),
    ).fetchall()


def ajouter(utilisatrice_id, type_contact, valeur, visibilite=None):
    connexion = get_db()
    connexion.execute(
        "INSERT INTO contact (utilisatrice_id, type, valeur, visibilite) VALUES (?, ?, ?, ?) "
        "ON CONFLICT (utilisatrice_id, type, valeur) DO UPDATE SET visibilite = excluded.visibilite",
        (utilisatrice_id, type_contact, valeur, visibilite or visibilite_par_defaut(type_contact)),
    )
    connexion.commit()


def changer_visibilite(identifiant, utilisatrice_id, visibilite):
    connexion = get_db()
    curseur = connexion.execute(
        "UPDATE contact SET visibilite = ? WHERE id = ? AND utilisatrice_id = ?",
        (visibilite, identifiant, utilisatrice_id),
    )
    connexion.commit()
    return curseur.rowcount > 0


def supprimer(identifiant, utilisatrice_id):
    connexion = get_db()
    curseur = connexion.execute(
        "DELETE FROM contact WHERE id = ? AND utilisatrice_id = ?", (identifiant, utilisatrice_id)
    )
    connexion.commit()
    return curseur.rowcount > 0
