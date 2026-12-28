"""Ajoute ou enlève les profils de test, en passant par les mêmes fonctions que le site."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from werkzeug.security import generate_password_hash

from db import get_db
from demo.profils import AMIES, COMMENTAIRES, DEMANDES, DOMAINE, MOT_DE_PASSE, PROFILS
from modeles import (
    amitie, commentaire, contact, evenement, interet, photo_profil, post, utilisatrice, vetement,
)
from routes.outils import effacer_photo, ranger_photo

IMAGES = Path(__file__).with_name("images")


def email_de(profil):
    return f"{profil['image']}@{DOMAINE}"


def lire_image(nom):
    return ranger_photo((IMAGES / f"{nom}.jpg").read_bytes()) if nom else None


def visibilite_de(profil, texte):
    return "amies" if texte in profil.get("reserve_aux_amies", ()) else "toutes"


def visibilite_du_contact(profil, type_contact, valeur):
    if profil.get("tout_public"):
        return "toutes"
    if visibilite_de(profil, valeur) == "amies":
        return "amies"
    return contact.visibilite_par_defaut(type_contact)


def vetements_de(profil):
    return [profil["vetement"], *profil.get("autres_vetements", [])]


def publier(auteur_id, publication, date_creation, visibilite):
    genre, *valeurs = publication
    communs = {"date_creation": date_creation, "visibilite": visibilite}
    if genre == "texte":
        return post.creer(auteur_id, valeurs[0], **communs)
    if genre == "photo":
        return post.creer(auteur_id, valeurs[1], photo=lire_image(valeurs[0]), **communs)
    if genre == "evenement":
        image, titre, lieu, jours, heure, texte = valeurs
        quand = (datetime.now() + timedelta(days=jours)).replace(hour=heure, minute=0)
        return post.creer(auteur_id, texte, photo=lire_image(image), evenement={
            "titre": titre, "lieu": lieu, "date_evenement": quand.strftime("%Y-%m-%d %H:%M"),
        }, **communs)
    image, titre, lieu, jours, texte = valeurs
    besoin_le = (datetime.now() + timedelta(days=jours)).strftime("%Y-%m-%d") if jours else None
    return post.creer(auteur_id, texte, photo=lire_image(image), entraide={
        "titre": titre, "lieu": lieu, "date_besoin": besoin_le,
    }, **communs)


def preparer_rencontres(identifiant, profil):
    """Photos de la carte, et demandes d'amitié envoyées aux vrais comptes par deux des profils."""
    for image, legende in profil["photos"]:
        photo_profil.ajouter(identifiant, lire_image(image), legende)
    photo_profil.marquer_proposees(identifiant)
    if profil.get("veut_etre_amie"):
        for compte in get_db().execute(
            "SELECT id FROM utilisatrice WHERE officielle = 0 AND email NOT LIKE ?", (f"%@{DOMAINE}",)
        ).fetchall():
            amitie.choisir(identifiant, compte["id"], "amie")


def creer_amities(ids):
    """ids : le numéro de compte de chaque profil, rangé par nom d'image."""
    for une, autre in AMIES:
        # L'autre d'abord, pour que « une » n'ait pas de notification en attente.
        amitie.choisir(ids[autre], ids[une], "amie")
        amitie.choisir(ids[une], ids[autre], "amie")
    for qui, a_qui in DEMANDES:
        amitie.choisir(ids[qui], ids[a_qui], "amie")


def ajouter():
    if any(utilisatrice.trouver_par_email(email_de(profil)) for profil in PROFILS):
        print("Les profils de test sont déjà là. Pour repartir de zéro : reinitialiser.")
        return
    mot_de_passe_hache = generate_password_hash(MOT_DE_PASSE)
    ids = []
    for profil in PROFILS:
        identifiant = utilisatrice.creer(profil["nom"], profil["ecole"], email_de(profil),
                                         mot_de_passe_hache, profil["promo"], profil["description"])
        ids.append(identifiant)
        utilisatrice.modifier_photo(identifiant, lire_image(f"portrait-{profil['image']}"))
        for type_contact, valeur in profil["contacts"]:
            contact.ajouter(identifiant, type_contact, valeur,
                            visibilite_du_contact(profil, type_contact, valeur))
        for categorie, (choix, importance) in profil["gouts"].items():
            interet.repondre(identifiant, categorie, choix, [], importance)
        for piece in vetements_de(profil):
            vetement.creer(identifiant, *piece, visibilite=visibilite_de(profil, piece[0]))
        utilisatrice.rendre_prive(identifiant, profil.get("prive", False))
        preparer_rencontres(identifiant, profil)
    creer_amities({profil["image"]: identifiant for profil, identifiant in zip(PROFILS, ids)})

    # On publie à tour de rôle, de la plus ancienne à la plus récente.
    maintenant = datetime.now(timezone.utc)
    total = sum(len(profil["posts"]) for profil in PROFILS)
    numero = 0
    for tour in range(max(len(profil["posts"]) for profil in PROFILS)):
        for rang, profil in enumerate(PROFILS):
            if tour >= len(profil["posts"]):
                continue
            date = (maintenant - timedelta(minutes=35 * (total - numero))).strftime("%Y-%m-%d %H:%M:%S")
            publication = profil["posts"][-1 - tour]
            identifiant = publier(ids[rang], publication, date, visibilite_de(profil, publication[-1]))
            numero += 1
            suivantes = [ids[(rang + pas) % len(ids)] for pas in range(1, 2 + (numero * 3) % 8)]
            # Une publication réservée n'est aimée et commentée que par des amies.
            lectrices = [qui for qui in suivantes if post.est_visible(identifiant, qui)]
            for lectrice in lectrices:
                post.aimer(identifiant, lectrice)
            if publication[0] == "evenement":
                for lectrice in lectrices[:4]:
                    evenement.participer(identifiant, lectrice)
            for pas, lectrice in enumerate(lectrices[:numero % 3]):
                commentaire.creer(identifiant, lectrice, COMMENTAIRES[(numero + pas) % len(COMMENTAIRES)])
    print(f"{len(ids)} profils et {total} publications ajoutés.")


def supprimer():
    connexion = get_db()
    motif = f"%@{DOMAINE}"
    photos = [ligne["photo"] for ligne in connexion.execute(
        "SELECT photo FROM utilisatrice WHERE email LIKE ? UNION "
        "SELECT post.photo FROM post JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
        "WHERE utilisatrice.email LIKE ? UNION "
        "SELECT vetement.photo FROM vetement JOIN utilisatrice ON utilisatrice.id = vetement.proprietaire_id "
        "WHERE utilisatrice.email LIKE ? UNION "
        "SELECT photo_profil.fichier FROM photo_profil "
        "JOIN utilisatrice ON utilisatrice.id = photo_profil.utilisatrice_id "
        "WHERE utilisatrice.email LIKE ?", (motif, motif, motif, motif),
    )]
    # Le reste (publications, likes, contacts…) part avec le compte, grâce à ON DELETE CASCADE.
    nombre = connexion.execute("DELETE FROM utilisatrice WHERE email LIKE ?", (motif,)).rowcount
    connexion.commit()
    for photo in photos:
        effacer_photo(photo)
    print(f"{nombre} profils de test supprimés, avec tout leur contenu.")
