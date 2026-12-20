from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from app import create_app
from db import get_db
from modeles import post, utilisatrice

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

COULEURS = ["#8A477B", "#789681", "#6A1F5B", "#4F7A5A", "#355542"]

NOMBRE_POSTS = 60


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
    maintenant = datetime.now(timezone.utc)
    for rang in range(NOMBRE_POSTS):
        i = NOMBRE_POSTS - 1 - rang
        avec_photo = i % 3 != 0
        contenu = LEGENDES[i % len(LEGENDES)] if avec_photo else TEXTES[i % len(TEXTES)]
        date = (maintenant - timedelta(hours=3 * i + 1)).strftime("%Y-%m-%d %H:%M:%S")
        post.creer(
            identifiants[i % len(identifiants)],
            contenu,
            avec_photo=avec_photo,
            couleur_photo=COULEURS[i % len(COULEURS)] if avec_photo else None,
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
