"""Dix profils de démonstration complets, faciles à enlever.

Depuis backend/ :
    .venv/bin/python profils_demo.py              ajoute les profils
    .venv/bin/python profils_demo.py --supprimer  les enlève avec tout leur contenu

Tout est inventé : les numéros en 06 39 98 sont réservés à la fiction et les
adresses en @demo.example n'existent pas. Les images (images_demo/) sont des dessins.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import current_app
from werkzeug.security import generate_password_hash

from app import create_app
from db import get_db
from modeles import (
    amitie, commentaire, contact, evenement, interet, photo_profil, post, utilisatrice, vetement,
)
from routes.outils import effacer_photo, ranger_photo

DOMAINE = "demo.example"
MOT_DE_PASSE = "aurea1234"
IMAGES = Path(__file__).with_name("images_demo")

# Photos : (image, légende ou None), de 2 à 5 par profil pour laisser des cases vides.
# Publications : ("photo", image, texte), ("texte", texte),
# ("evenement", image ou None, titre, lieu, dans combien de jours, heure, texte),
# ("entraide", image ou None, titre, lieu, dans combien de jours ou None, texte).
PROFILS = [
    {"nom": "Jeanne Morel", "ecole": "ENPC", "promo": 2027, "image": "jeanne",
     "description": "Génie civil, folle de ponts et de randonnée. Je prépare le tour du Mont-Blanc cet été.",
     "photos": [("photo-montagne", "Mon terrain de jeu"), ("photo-pont", "Les ponts, ma passion"), ("photo-escalade", "Le mardi soir"),
                ("photo-chat-carton", None)],
     "contacts": [("instagram", "demo.jeanne.morel"), ("telephone", "06 39 98 00 01"), ("snapchat", "demo-jeanne")],
     "gouts": {"sport": (["Randonnée", "Escalade", "Course à pied"], 9), "voyage": (["Montagne", "Sac à dos"], 8),
               "science": (["Génie civil", "Architecture"], 7), "recherche": (["Trouver une partenaire de sport", "Trouver une mentor"], None)},
     "posts": [("photo", "photo-pont", "Visite de chantier ce matin, je ne m'en lasse pas."),
               ("texte", "Qui a déjà fait le tour du Mont-Blanc en autonomie ? Je prends tous les conseils."),
               ("evenement", "photo-montagne", "Rando en forêt de Fontainebleau", "Gare de Lyon", 12, 9, "15 km, niveau tranquille. On pique-nique en route."),
               ("photo", "photo-montagne", "Souvenir de l'été dernier.")],
     "vetement": ("Veste de pluie légère", "sport", "M", "Champs-sur-Marne", "pret")},
    {"nom": "Fatou Diallo", "ecole": "Centrale Paris", "promo": 2026, "image": "fatou",
     "description": "Énergie et climat. Présidente de l'asso danse, toujours partante pour un concert.",
     "photos": [("photo-concert", "Toujours au premier rang"), ("photo-ville", None), ("photo-gateau", "Pour les anniversaires des copines"),
                ("photo-chat-fete", "L'ambiance de l'asso"), ("photo-cafe", None)],
     "veut_etre_amie": True,
     "contacts": [("whatsapp", "06 39 98 00 02"), ("instagram", "demo.fatou.diallo"), ("linkedin", "Fatou Diallo (démo)")],
     "gouts": {"danse": (["Afro", "Hip-hop", "Salsa"], 10), "musique": (["Pop", "Jazz"], 7), "association": (["Club danse"], 9),
               "science": (["Énergie", "Climat"], 8), "recherche": (["Me faire des amies", "Être mentor"], None)},
     "posts": [("photo", "photo-concert", "Hier soir, j'en ai encore des frissons."),
               ("evenement", None, "Initiation salsa", "Gymnase du campus, Gif-sur-Yvette", 6, 19, "Débutantes bienvenues, aucune partenaire nécessaire."),
               ("texte", "Mon stage est validé ! Six mois sur les réseaux électriques, trop hâte."),
               ("entraide", None, "Une enceinte portable", "Gif-sur-Yvette", 5, "Pour le cours de salsa, je la rends le soir même.")],
     "vetement": ("Robe rouge de soirée", "robe_gala", "40", "Gif-sur-Yvette", "pret"),
     "autres_vetements": [
         ("Escarpins de salsa", "chaussures", "39", "Gif-sur-Yvette", "pret"),
         ("Sac bandoulière prune", "sac", "Unique", "Gif-sur-Yvette", "pret"),
         ("Trench de mi-saison", "manteau", "M", "Gif-sur-Yvette", "pret"),
         ("Chemise blanche d'entretien", "chemise", "M", "Gif-sur-Yvette", "pret"),
         ("Jupe plissée", "jupe", "40", "Gif-sur-Yvette", "don"),
         ("Robe d'été à pois", "robe", "40", "Gif-sur-Yvette", "pret"),
         ("Robe portefeuille lilas", "robe", "38", "Gif-sur-Yvette", "don"),
     ]},
    {"nom": "Mei Chen", "ecole": "Centrale Paris", "promo": 2027, "image": "mei",
     "description": "Informatique, jeux de société et ramen. J'apprends le violon, mes voisines en souffrent.",
     "photos": [("photo-code", "Mon habitat naturel"), ("photo-chat-noir", "Pixel, mon assistant"), ("photo-cafe", None)],
     "contacts": [("discord", "demo_meichen"), ("telegram", "demo_meichen"), ("email", f"mei.chen@{DOMAINE}")],
     "gouts": {"science": (["Informatique", "Intelligence artificielle", "Cybersécurité"], 9), "jeu": (["Jeux de société", "Escape games"], 8),
               "instrument": (["Violon"], 5), "manga": (["Shōjo", "Slice of life"], 7), "quotidien": (["Couche-tard", "Team chat"], None)},
     "posts": [("photo", "photo-code", "Il est 2 h, le bug est trouvé. C'était une virgule."),
               ("evenement", None, "Soirée escape game maison", "Résidence Kley, Palaiseau", 9, 20, "J'ai fabriqué les énigmes, venez les casser."),
               ("photo", "photo-chat-noir", "Mon assistant de nuit."),
               ("texte", "Quelqu'une pour monter une équipe au prochain hackathon ?")],
     "vetement": ("Sweat à étoile", "pull", "S", "Palaiseau", "don")},
    {"nom": "Alice Lambert", "ecole": "Polytechnique", "promo": 2026, "image": "alice",
     "description": "Agronomie, plantes d'appartement et longues siestes. Je donne des boutures !",
     "photos": [("photo-plante", "Une parmi douze"), ("photo-chat-sieste", "Le dimanche idéal")],
     "contacts": [("telephone", "06 39 98 00 04"), ("messenger", "demo.alice.lambert")],
     "gouts": {"quotidien": (["Fan de plantes", "Adepte des siestes", "Accro au thé"], 8), "science": (["Agronomie", "Environnement"], 9),
               "engagement": (["Écologie", "Protection des animaux"], 9), "creation": (["Aquarelle", "Céramique"], 6)},
     "posts": [("photo", "photo-plante", "Elle a doublé de taille depuis septembre."),
               ("entraide", None, "Arroser mes plantes une semaine", "Palaiseau", 11, "Il y en a douze, je laisse un mode d'emploi."),
               ("photo", "photo-chat-sieste", "Dimanche."),
               ("texte", "Boutures de monstera à donner, il suffit d'apporter un petit pot.")],
     "vetement": ("Gilet en laine", "pull", "M", "Palaiseau", "pret")},
    {"nom": "Priya Sharma", "ecole": "Mines Paris", "promo": 2025, "image": "priya",
     "description": "Data et santé. Je cuisine beaucoup trop, venez m'aider à finir les plats.",
     "photos": [("photo-gateau", "Il penche, mais il est bon"), ("photo-cafe", "Le brunch, c'est sacré"), ("photo-livres", None),
                ("photo-ville", "Mon quartier")],
     "contacts": [("instagram", "demo.priya.sharma"), ("whatsapp", "06 39 98 00 05"), ("email", f"priya.sharma@{DOMAINE}")],
     "gouts": {"cuisine": (["Brunch", "Italienne", "Street food"], 10), "science": (["Santé", "Big data", "Intelligence artificielle"], 8),
               "danse": (["Bollywood"], 7), "film": (["Bollywood", "Comédie romantique"], 6), "recherche": (["Être mentor", "Parler stages et carrière"], None)},
     "posts": [("photo", "photo-gateau", "Premier gâteau à étages de ma vie. Il penche, mais il tient."),
               ("evenement", "photo-cafe", "Brunch partagé", "Maison des Mines, Paris 5e", 13, 11, "Chacune apporte un plat, je fais le café."),
               ("texte", "Si tu cherches un stage en santé, écris-moi : je partage mes contacts avec plaisir."),
               ("photo", "photo-cafe", "Révisions, troisième café.")],
     "vetement": ("Châle brodé doré", "accessoire", "Unique", "Paris 5e", "pret")},
    {"nom": "Lina Haddad", "ecole": "ENSTA", "promo": 2027, "image": "ines",
     "description": "Construction navale. Je fais de la voile dès qu'il y a du vent, et du yoga quand il n'y en a pas.",
     "photos": [("photo-mer", "Là où je suis bien"), ("photo-ville", None), ("photo-chat-roux", "Mousse, le chat du port"),
                ("photo-montagne", None), ("photo-concert", "L'été dernier")],
     "contacts": [("snapchat", "demo-lina-h"), ("instagram", "demo.lina.haddad"), ("telephone", "06 39 98 00 06")],
     "gouts": {"sport": (["Voile", "Yoga", "Natation"], 10), "langue": (["Français", "Arabe", "Anglais"], None),
               "voyage": (["Sac à dos"], 7), "sortie": (["Pique-nique", "Concerts"], 6)},
     "posts": [("photo", "photo-mer", "Retour au port après huit heures en mer."),
               ("texte", "On cherche encore deux équipières pour la course de l'EDHEC. Aucun niveau exigé, juste l'envie."),
               ("entraide", None, "Un sac de couchage chaud", "Palaiseau", 15, "Pour un week-end en mer, je le rends lavé."),
               ("photo", "photo-ville", "Paris la nuit, vue du bateau.")],
     "vetement": ("Marinière classique", "tshirt", "S", "Palaiseau", "don")},
    {"nom": "Lucie Bernard", "ecole": "ENSAE", "promo": 2026, "image": "lucie",
     "description": "Statistiques le jour, romans la nuit. Je tiens le club de lecture.",
     "photos": [("photo-livres", "Ma pile à lire"), ("photo-chat-blanc", "Elle juge mes lectures")],
     "contacts": [("email", f"lucie.bernard@{DOMAINE}"), ("telephone", "06 39 98 00 07")],
     "gouts": {"litterature": (["Romans contemporains", "Essais", "Classiques", "Féminisme"], 10), "association": (["Club de lecture"], 9),
               "quotidien": (["Grande lectrice", "Accro au café", "Casanière"], None), "science": (["Finance", "Statistiques"], 6)},
     "posts": [("photo", "photo-livres", "Ma pile à lire ne descend jamais."),
               ("evenement", "photo-livres", "Club de lecture : Annie Ernaux", "Bibliothèque de l'ENSAE", 16, 18, "Pas besoin d'avoir fini le livre."),
               ("texte", (
                   "Petit bilan de lecture de l'année : 41 romans, 6 essais, et un manuel de statistiques bayé"
                   "siennes que je refuse de compter comme un loisir. Ma plus belle surprise, c'est un roman t"
                   "rouvé dans une boîte à livres, sans couverture, dont j'ai dû chercher le titre pendant deu"
                   "x semaines. Ma plus grosse déception, je la garde pour le club. Et vous, vous lisez quoi e"
                   "n ce moment ? Je cherche quelque chose de drôle, pour changer, et de court, parce que les "
                   "partiels arrivent. Je prête tous mes livres !")),
               ("photo", "photo-chat-blanc", "Elle juge mes choix de lecture.")],
     "vetement": ("Blazer bordeaux", "veste", "38", "Palaiseau", "pret")},
    {"nom": "Aminata Koné", "ecole": "ENPC", "promo": 2026, "image": "aminata",
     "description": "Ville durable et chantiers. Déléguée de promo, bavarde, toujours en retard de cinq minutes.",
     "photos": [("photo-chantier", "Mon bureau"), ("photo-ville", "Un jour, je construirai ça"), ("photo-concert", None)],
     "contacts": [("whatsapp", "06 39 98 00 08"), ("snapchat", "demo-ami-kone"), ("instagram", "demo.ami.kone"), ("linkedin", "Aminata Koné (démo)")],
     "gouts": {"science": (["Génie civil", "Architecture", "Environnement"], 9), "engagement": (["Femmes dans les sciences", "Égalité femmes-hommes"], 10),
               "sortie": (["Restaurant", "Concerts", "Café entre amies"], 7), "quotidien": (["Bavarde", "Toujours dehors"], None)},
     "posts": [("photo", "photo-chantier", "Mon bureau pour les quatre prochains mois."),
               ("texte", "Rappel : vous avez votre place sur un chantier. Et le droit à un casque à la bonne taille."),
               ("evenement", None, "Table ronde : femmes sur les chantiers", "Amphi Navier, ENPC", 20, 18, "Trois anciennes viennent raconter leur parcours."),
               ("photo", "photo-ville", "Un jour, je construirai l'une de ces tours.")],
     "vetement": ("Chemise jaune", "chemise", "L", "Champs-sur-Marne", "pret")},
    {"nom": "Elena Rossi", "ecole": "Polytechnique", "promo": 2025, "image": "elena",
     "description": "Électronique et espace. Je viens de Turin, et je cherche avec qui parler italien.",
     "photos": [("photo-soudure", "Un satellite, en vrai"), ("photo-escalade", "Mon premier 6a"), ("photo-montagne", None),
                ("photo-plante", None)],
     "contacts": [("telegram", "demo_elena_rossi"), ("email", f"elena.rossi@{DOMAINE}")],
     "gouts": {"science": (["Aéronautique", "Astronomie", "Informatique"], 10), "langue": (["Italien", "Français", "Anglais"], 8),
               "cuisine": (["Italienne"], 9), "sport": (["Escalade", "Course à pied"], 6), "recherche": (["Pratiquer une langue", "Me faire des amies"], None)},
     "posts": [("photo", "photo-soudure", "La carte du nanosatellite est prête. Personne ne respire."),
               ("entraide", None, "Relire ma lettre de motivation en français", "En ligne", 7, "Une page seulement. J'offre un tiramisu."),
               ("photo", "photo-escalade", "Premier 6a !"),
               ("texte", "Échange italien contre français, une heure par semaine autour d'un café ?")],
     "vetement": ("Manteau bleu nuit", "manteau", "M", "Palaiseau", "pret")},
    {"nom": "Nour Benkirane", "ecole": "ENSTA", "promo": 2026, "image": "nour",
     "description": "Robotique et vélo. Je répare le tien si tu m'aides en thermodynamique.",
     "photos": [("photo-velo", "Remis à neuf par mes soins"), ("photo-chat-roux", "Mon voisin de palier"), ("photo-chantier", None)],
     "veut_etre_amie": True,
     "contacts": [("telephone", "06 39 98 00 10"), ("instagram", "demo.nour.bk"), ("discord", "demo_nour")],
     "gouts": {"sport": (["VTT", "Randonnée"], 8), "science": (["Informatique", "Énergie"], 8), "creation": (["Bricolage", "Couture"], 7),
               "engagement": (["Femmes dans les sciences", "Aide aux devoirs"], 9), "recherche": (["Réviser à plusieurs", "Trouver une mentor"], None)},
     "posts": [("photo", "photo-velo", "Trouvé dans une cave, remis à neuf en trois week-ends."),
               ("evenement", None, "Atelier réparation de vélos", "Local vélo, ENSTA", 8, 14, "Viens avec ton vélo, on a les outils."),
               ("entraide", None, "Réviser la thermodynamique", "Palaiseau", 10, "Partiel dans deux semaines, je suis perdue."),
               ("photo", "photo-chat-roux", "Mon voisin de palier.")],
     "vetement": ("Pantalon cargo", "pantalon", "38", "Palaiseau", "don")},
]

COMMENTAIRES = ["Trop bien !", "Je viens avec plaisir.", "J'adore.", "On en parle demain ?", "Bravo à toi !",
                "Ça donne envie.", "Je suis partante.", "Magnifique !"]


def email_de(profil):
    return f"{profil['image']}@{DOMAINE}"


def lire_image(nom):
    return ranger_photo((IMAGES / f"{nom}.jpg").read_bytes()) if nom else None


def publier(auteur_id, publication, date_creation):
    genre, *valeurs = publication
    communs = {"date_creation": date_creation}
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


def ajouter():
    if any(utilisatrice.trouver_par_email(email_de(profil)) for profil in PROFILS):
        print("Les profils de démonstration sont déjà là.")
        return
    mot_de_passe_hache = generate_password_hash(MOT_DE_PASSE)
    ids = []
    for profil in PROFILS:
        identifiant = utilisatrice.creer(profil["nom"], profil["ecole"], email_de(profil),
                                         mot_de_passe_hache, profil["promo"], profil["description"])
        ids.append(identifiant)
        utilisatrice.modifier_photo(identifiant, lire_image(f"portrait-{profil['image']}"))
        for type_contact, valeur in profil["contacts"]:
            contact.ajouter(identifiant, type_contact, valeur)
        for categorie, (choix, importance) in profil["gouts"].items():
            interet.repondre(identifiant, categorie, choix, [], importance)
        for piece in [profil["vetement"], *profil.get("autres_vetements", [])]:
            vetement.creer(identifiant, *piece)
        preparer_rencontres(identifiant, profil)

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
            identifiant = publier(ids[rang], publication, date)
            numero += 1
            amies = [ids[(rang + pas) % len(ids)] for pas in range(1, 2 + (numero * 3) % 8)]
            for amie in amies:
                post.aimer(identifiant, amie)
            if publication[0] == "evenement":
                for amie in amies[:4]:
                    evenement.participer(identifiant, amie)
            for pas, amie in enumerate(amies[:numero % 3]):
                commentaire.creer(identifiant, amie, COMMENTAIRES[(numero + pas) % len(COMMENTAIRES)])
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
    print(f"{nombre} profils de démonstration supprimés.")


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        print(f"Base : {current_app.config['DATABASE']}")
        supprimer() if "--supprimer" in sys.argv else ajouter()
