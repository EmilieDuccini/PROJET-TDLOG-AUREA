import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import current_app

from werkzeug.security import generate_password_hash

from app import create_app
from db import get_db
from modeles import demande, entraide, evenement, interet, post, utilisatrice, vetement

MOT_DE_PASSE = "aurea1234"

UTILISATRICES = [
    ("Camille Roux", "ENPC", 2024, "camille.roux@ecole.fr",
     "Élève ingénieure en génie civil. Passionnée de chantiers, de vélo et de cuisine végétarienne."),
    ("Inès Martin", "Centrale Paris", 2025, "ines.martin@ecole.fr",
     "Étudiante en mécanique et énergie. Toujours partante pour un café ou une sortie sport."),
    ("Sarah Benali", "Mines Paris", 2026, "sarah.benali@ecole.fr",
     "Je m'intéresse à la transition énergétique et à l'urbanisme durable."),
    ("Léa Fontaine", "ENSTA", 2023, "lea.fontaine@ecole.fr",
     "Ingénieure en devenir, fan de randonnée et de photo argentique."),
    ("Marie Dubois", "ENSAE", 2025, "marie.dubois@ecole.fr",
     "Statistiques, finance et théâtre amateur."),
    ("Chloé Laurent", "Polytechnique", 2024, "chloe.laurent@ecole.fr",
     "Physique, maquettes 3D et escalade le week-end."),
    ("Aïcha Mensah", "ENPC", 2025, "aicha.mensah@ecole.fr",
     "En échange à l'étranger, je partage mes bons plans."),
    ("Juliette Petit", "Centrale Paris", 2024, "juliette.petit@ecole.fr",
     "Au bureau des élèves, toujours une idée de sortie."),
]

TEXTES = [
    "Première semaine de stage, je découvre les coulisses d'un chantier. Plein de questions en tête !",
    "Qui a une bonne adresse pour une robe de gala ? Merci à toutes pour l'échange de vêtements, c'était génial.",
    "Sortie vélo ce dimanche matin autour du bois de Vincennes. Qui vient ?",
    "Projet TDLOG rendu, on est fières de nous. Une équipe au top.",
    "Quelqu'un connaît un bon cours de Python pour débutantes ?",
    "Petit café entre ingénieures demain midi à la cantine, toutes bienvenues.",
    "Conférence sur les matériaux bas carbone mardi soir, je partage le lien dans les commentaires.",
]

LEGENDES = [
    "Vue de la mairie après les travaux",
    "Atelier maquettes ce week-end",
    "Mon bureau du jour",
    "Coucher de soleil depuis le chantier",
    "Pique-nique de l'équipe",
]

DEGRADES = [
    ("#7A45A3", "#1D1920"),
    ("#E2C377", "#5E2D84"),
    ("#5E2D84", "#0D0B0E"),
    ("#C9A24B", "#3B3342"),
    ("#BE95E0", "#2B2530"),
]

COTE_IMAGE = 320

NOMBRE_POSTS = 60


def hex_vers_rvb(couleur):
    return tuple(int(couleur[i:i + 2], 16) for i in (1, 3, 5))


def morceau_png(type_morceau, donnees):
    corps = type_morceau + donnees
    return struct.pack(">I", len(donnees)) + corps + struct.pack(">I", zlib.crc32(corps))


def ecrire_degrade(chemin, couleur_haut, couleur_bas):
    haut, bas = hex_vers_rvb(couleur_haut), hex_vers_rvb(couleur_bas)
    centre = (COTE_IMAGE - 1) / 2
    lignes = bytearray()
    for y in range(COTE_IMAGE):
        lignes.append(0)
        for x in range(COTE_IMAGE):
            m = 0.6 * y / (COTE_IMAGE - 1) + 0.4 * x / (COTE_IMAGE - 1)
            ecart = ((x - centre) ** 2 + (y - centre) ** 2) / (2 * centre ** 2)
            lumiere = 1.12 - 0.42 * ecart
            for a, b in zip(haut, bas):
                lignes.append(max(0, min(255, int((a + (b - a) * m) * lumiere))))
    en_tete = struct.pack(">IIBBBBB", COTE_IMAGE, COTE_IMAGE, 8, 2, 0, 0, 0)
    chemin.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + morceau_png(b"IHDR", en_tete)
        + morceau_png(b"IDAT", zlib.compress(bytes(lignes), 9))
        + morceau_png(b"IEND", b"")
    )


def fabriquer_images():
    dossier = Path(current_app.config["UPLOADS"])
    dossier.mkdir(parents=True, exist_ok=True)
    noms = []
    for rang, (haut, bas) in enumerate(DEGRADES):
        nom = f"demo-{rang}.png"
        ecrire_degrade(dossier / nom, haut, bas)
        noms.append(nom)
    return noms


BDE = ("BDE CentraleSupélec", "CentraleSupélec", None, "bde.demo@ecole.fr",
       "Compte officiel de démonstration. Les soirées et les galas du campus.")

EVENEMENTS = [
    (8, 9, 22, "Soirée de rentrée à CentraleSupélec", "Gif-sur-Yvette, bâtiment Eiffel", True, True,
     "Navettes gratuites toute la nuit et équipe de prévention sur place.", [0, 1, 2, 3, 4, 6, 7]),
    (8, 30, 20, "Gala de printemps", "Paris 7e", True, True,
     "Tenue de soirée. Pense à la garde-robe pour trouver ta robe !", [0, 2, 5, 7]),
    (1, 3, 19, "Soirée jeux de société", "Résidence universitaire, Champs-sur-Marne", False, True,
     "J'ai Codenames et Dixit, ramenez de quoi grignoter.", [2, 5]),
    (5, 6, 10, "Séance d'escalade pour débutantes", "Salle de bloc, Massy", False, False,
     "Je prête mes chaussons en 38. Écrivez-moi en commentaire !", []),
]

ENTRAIDES = [
    (4, "Un appareil à raclette", "Palaiseau", 14, False,
     "On sera huit, je le rends propre le lendemain. Promis !"),
    (6, "Aide pour porter un canapé", "Noisy-le-Grand", 5, False,
     "Troisième étage sans ascenseur, pizza offerte aux volontaires."),
    (2, "Relire mon rapport de stage", None, 8, False, "Une trentaine de pages sur les réseaux de chaleur."),
    (7, "Comment réagir à une remarque sexiste en stage ?", None, None, True,
     "Mon tuteur en fait souvent devant l'équipe. Est-ce que quelqu'une a vécu ça ?"),
]

URGENCES = [
    (3, "protection", "ENSTA"),
    (5, "rentrer", "Polytechnique"),
    (1, "chargeur", "Centrale Paris"),
]

VETEMENTS = [
    (1, "Robe longue bordeaux à paillettes", "robe_gala", "38", "Paris 5e", "pret",
     "Portée une seule fois pour un gala. À laver à la main."),
    (3, "Veste de ski imperméable", "sport", "M", "Palaiseau", "pret", "Très chaude, avec poche pour le forfait."),
    (4, "Tailleur violet pour entretien", "veste", "38", "Palaiseau", "pret", "Elle porte chance : deux stages obtenus !"),
    (2, "Pantalon de costume rayé", "costume", "40", "Paris 6e", "pret", None),
    (6, "Chemise blanche classique", "chemise", "S", "Champs-sur-Marne", "don", "Un peu juste pour moi, comme neuve."),
    (7, "Petite robe lilas à pois", "robe", "36", "Gif-sur-Yvette", "pret", "Parfaite pour une garden-party."),
    (5, "Pull torsadé moutarde", "pull", "L", "Palaiseau", "don", "Tricoté par ma grand-mère, il cherche une nouvelle maison."),
    (1, "Escarpins dorés", "chaussures", "39", "Paris 5e", "pret", "Talon de 7 cm."),
    (3, "Chapeau de feutre", "chapeau", "Unique", "Palaiseau", "pret", None),
    (6, "Trench beige", "manteau", "M", "Champs-sur-Marne", "pret", "Ceinture d'origine incluse."),
    (4, "Jupe plissée rose", "jupe", "36", "Palaiseau", "don", None),
    (2, "Jean droit bleu", "pantalon", "38", "Paris 6e", "don", "Taille haute."),
    (7, "Pochette de soirée prune", "sac", "Unique", "Gif-sur-Yvette", "pret", None),
    (5, "Collier de perles", "accessoire", "Unique", "Palaiseau", "pret", "Fantaisie, mais du plus bel effet."),
    (0, "T-shirt étoile", "tshirt", "S", "Champs-sur-Marne", "don", None),
    (0, "Robe de cocktail violette", "robe", "38", "Champs-sur-Marne", "pret", "Ceinture satinée, tissu épais."),
]


GOUTS = {
    1: {"sport": (["Escalade", "Course à pied", "Natation"], [], 8), "cuisine": (["Brunch", "Italienne"], [], 6),
        "sortie": (["Café entre amies", "Concerts"], [], None), "musique": (["Pop", "Jazz"], ["Clara Luciani"], 7)},
    2: {"litterature": (["Essais", "Romans contemporains"], ["Annie Ernaux"], 9), "langue": (["Français", "Arabe", "Anglais"], [], None),
        "engagement": (["Écologie", "Femmes dans les sciences"], [], 9), "association": (["Asso écologie"], ["Elles Bougent"], None)},
    3: {"creation": (["Photographie"], ["Photo argentique"], 10), "sport": (["Randonnée", "Ski alpin", "VTT"], [], 7),
        "voyage": (["Sac à dos", "Montagne"], [], 8), "pays": (["Islande", "Japon"], [], None)},
    4: {"creation": (["Théâtre", "Écriture"], [], 9), "association": (["Club théâtre"], [], 8),
        "film": (["Cinéma d'auteur", "Comédie dramatique"], ["Agnès Varda"], 7), "science": (["Finance", "Statistiques"], [], None)},
    5: {"sport": (["Escalade", "Yoga"], [], 10), "jeu": (["Jeux de société", "Escape games"], ["Dixit"], 6),
        "manga": (["Shōjo", "Slice of life"], ["Nana"], 8)},
    6: {"voyage": (["Échange universitaire", "City-trip"], [], 9), "langue": (["Français", "Anglais", "Wolof"], [], None),
        "danse": (["Afro", "Hip-hop"], [], 9), "cuisine": (["Africaine", "Street food"], [], 7)},
    7: {"association": (["Bureau des élèves", "Comité gala"], [], 9), "sortie": (["Soirées étudiantes", "Galas", "Karaoké"], [], 8),
        "serie": (["Comédie", "Sitcom"], ["Fleabag"], 5), "danse": (["Rock", "Salsa"], [], 6)},
}


def ajouter_gouts():
    if get_db().execute("SELECT 1 FROM gout").fetchone() is not None:
        return
    for rang, reponses in GOUTS.items():
        compte = utilisatrice.trouver_par_email(UTILISATRICES[rang][3])
        if compte is not None:
            for categorie, (choix, libres, importance) in reponses.items():
                interet.repondre(compte["id"], categorie, choix, libres, importance)
    print("Intérêts d'exemple ajoutés.")


def ajouter_exemples():
    connexion = get_db()
    if utilisatrice.trouver_par_email(BDE[3]) is not None:
        print("Les exemples sont déjà là.")
        return
    comptes = [utilisatrice.trouver_par_email(ligne[3]) for ligne in UTILISATRICES]
    if None in comptes:
        print("Les comptes de démonstration ont été supprimés : aucun exemple ajouté.")
        return
    ids = [compte["id"] for compte in comptes]
    nom, ecole, promo, email, description = BDE
    ids.append(utilisatrice.creer(nom, ecole, email, generate_password_hash(MOT_DE_PASSE), promo, description))
    utilisatrice.officialiser(email)

    images = fabriquer_images()
    aujourd_hui = datetime.now()

    for auteur, jours, heure, titre, lieu, officiel, avec_bouton, texte, participantes in EVENEMENTS:
        quand = (aujourd_hui + timedelta(days=jours)).replace(hour=heure, minute=0)
        identifiant = post.creer(ids[auteur], texte, evenement={
            "titre": titre, "lieu": lieu, "date_evenement": quand.strftime("%Y-%m-%d %H:%M"),
            "officiel": int(officiel), "organisateur": nom if officiel else None,
            "avec_bouton": int(avec_bouton),
        })
        for rang in participantes:
            evenement.participer(identifiant, ids[rang])

    for auteur, titre, lieu, jours, anonyme, texte in ENTRAIDES:
        besoin_le = None
        if jours is not None:
            besoin_le = (aujourd_hui + timedelta(days=jours)).strftime("%Y-%m-%d")
        post.creer(ids[auteur], texte, anonyme=anonyme, entraide={
            "titre": titre, "lieu": lieu, "date_besoin": besoin_le,
        })

    for auteur, besoin, campus in URGENCES:
        post.creer(ids[auteur], "", anonyme=True, entraide={
            "titre": entraide.BESOINS[besoin]["libelle"], "lieu": campus, "besoin": besoin,
        })

    mienne = post.creer(ids[0], "", entraide={"titre": "Une perceuse pour samedi", "lieu": "Champs-sur-Marne"})
    entraide.aider(mienne, ids[5], "J'en ai une, passe la prendre vendredi soir !", ("instagram", "demo.chloe.laurent"))

    post.creer(
        ids[1], "Superbe sortie vélo avec @Camille Roux et @Sarah Benali, on recommence quand ?",
        photos=[images[1]], mentions=[ids[0], ids[2]],
    )
    post.creer(
        ids[4], "Est-ce que vous aussi vous vous sentez parfois illégitimes en école d'ingé ?", anonyme=True,
    )
    post.creer(ids[3], "", photos=[images[3], images[0], images[2]])

    pieces = {}
    for proprietaire, titre, categorie, taille, lieu, mode, texte in VETEMENTS:
        pieces[titre] = vetement.creer(ids[proprietaire], titre, categorie, taille, lieu, mode, texte)

    samedi = (aujourd_hui + timedelta(days=10)).strftime("%Y-%m-%d")
    demande.emprunter(pieces["Robe de cocktail violette"], ids[1], samedi, "C'est pour le gala, j'en prendrai soin !")
    demande.emprunter(pieces["Robe longue bordeaux à paillettes"], ids[0], samedi, "Elle est magnifique.")
    demande.shotgun(pieces["Jupe plissée rose"], ids[0])
    print(f"Exemples ajoutés : {len(EVENEMENTS)} événements, {len(ENTRAIDES) + len(URGENCES) + 1} entraides, "
          f"3 publications et {len(VETEMENTS)} vêtements.")


def remplir():
    connexion = get_db()
    deja = connexion.execute("SELECT COUNT(*) AS n FROM utilisatrice").fetchone()["n"]
    if deja > 0:
        for _, _, _, email, description in UTILISATRICES:
            utilisatrice.completer_description(email, description)
        print("La base contient déjà des données : seules les descriptions manquantes ont été ajoutées.")
        return
    mot_de_passe_hache = generate_password_hash(MOT_DE_PASSE)
    identifiants = [
        utilisatrice.creer(nom, ecole, email, mot_de_passe_hache, promo, description)
        for nom, ecole, promo, email, description in UTILISATRICES
    ]
    images = fabriquer_images()
    maintenant = datetime.now(timezone.utc)
    for rang in range(NOMBRE_POSTS):
        i = NOMBRE_POSTS - 1 - rang
        avec_photo = i % 3 != 0
        contenu = LEGENDES[i % len(LEGENDES)] if avec_photo else TEXTES[i % len(TEXTES)]
        date = (maintenant - timedelta(hours=3 * i + 1)).strftime("%Y-%m-%d %H:%M:%S")
        post.creer(
            identifiants[i % len(identifiants)],
            contenu,
            photos=[images[i % len(images)]] if avec_photo else [],
            nb_likes=12 + (i * 37) % 240,
            nb_commentaires=(i * 7) % 30,
            date_creation=date,
        )
    print(f"{len(identifiants)} utilisatrices et {NOMBRE_POSTS} publications ajoutées.")
    print(f"Compte de test : {UTILISATRICES[0][3]} / {MOT_DE_PASSE}")


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        remplir()
        ajouter_exemples()
        ajouter_gouts()
