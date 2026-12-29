import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

try:
    from demo import installation, profils
except ModuleNotFoundError as erreur:
    raise unittest.SkipTest("Le dossier demo/ a été supprimé.") from erreur

from app import create_app
from db import get_db, init_db
from modeles import amitie, photo_profil, utilisatrice, vetement, visibilite
from modeles.catalogue import choix_de
from modeles.contact import TYPES
from routes.auth import ECOLES
from routes.contacts import verifier


class TestDemo(unittest.TestCase):
    def test_donnees_valides(self):
        for profil in profils.PROFILS:
            self.assertIn(profil["ecole"], ECOLES)
            types = Counter(type_photo for _, type_photo, _ in profil["photos"])
            self.assertLessEqual(types.keys(), photo_profil.TYPES.keys())
            self.assertLessEqual(max(types.values()), photo_profil.PHOTOS_PAR_TYPE)
            for type_contact, valeur in profil["contacts"]:
                self.assertIn(type_contact, TYPES)
                self.assertEqual(verifier(type_contact, valeur), (valeur, None))
            for categorie, (choix, _) in profil["gouts"].items():
                self.assertEqual([c for c in choix if c not in choix_de(categorie)], [], profil["nom"])
            pieces = installation.vetements_de(profil)
            textes = [piece[0] for piece in pieces] + [publication[-1] for publication in profil["posts"]]
            textes += [valeur for _, valeur in profil["contacts"]]
            for reserve in profil.get("reserve_aux_amies", ()):
                self.assertIn(reserve, textes)
            for piece in pieces:
                _, categorie, taille, _, mode = piece
                self.assertIn(categorie, vetement.CATEGORIES)
                self.assertIn(taille, vetement.TAILLES)
                self.assertIn(mode, vetement.MODES)

    def test_ajout_puis_suppression_sans_reste(self):
        with tempfile.TemporaryDirectory() as dossier:
            app = create_app()
            app.config.update(DATABASE=str(Path(dossier) / "d.db"), UPLOADS=str(Path(dossier) / "photos"))
            with app.app_context():
                init_db()
                camille = utilisatrice.creer("Camille", "ENPC", "camille@enpc.fr", "x")
                installation.ajouter()
                installation.ajouter()
                compter = lambda table: get_db().execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                self.assertEqual((compter("utilisatrice"), compter("post")), (11, 40))
                nb_photos = compter("photo_profil")
                for profil in profils.PROFILS:
                    compte = utilisatrice.trouver_par_email(installation.email_de(profil))
                    par_type = Counter(photo["type"] for photo in photo_profil.lister(compte["id"]))
                    self.assertEqual(par_type.keys(), photo_profil.TYPES.keys())
                    self.assertGreaterEqual(sum(par_type.values()), 10)
                    self.assertLessEqual(max(par_type.values()), photo_profil.PHOTOS_PAR_TYPE)
                installation.completer()  # rien à ajouter la deuxième fois
                choix = 2 + 2 * len(profils.AMIES) + len(profils.DEMANDES)
                self.assertEqual((compter("photo_profil"), compter("rencontre")), (nb_photos, choix))
                installation.supprimer()
                self.assertIsNotNone(utilisatrice.trouver_par_id(camille))
                for table in ("post", "aime", "commentaire", "contact", "gout", "evenement", "entraide", "vetement", "photo_post",
                              "photo_profil", "rencontre"):
                    self.assertEqual(compter(table), 0, table)
                self.assertEqual(list((Path(dossier) / "photos").iterdir()), [])

    def test_tous_les_cas_sont_la_pour_fatou(self):
        with tempfile.TemporaryDirectory() as dossier:
            app = create_app()
            app.config.update(DATABASE=str(Path(dossier) / "d.db"), UPLOADS=str(Path(dossier) / "photos"))
            with app.app_context():
                init_db()
                installation.ajouter()
                ids = {profil["image"]: utilisatrice.trouver_par_email(installation.email_de(profil))["id"]
                       for profil in profils.PROFILS}
                client = app.test_client()
                with client.session_transaction() as session:
                    session["utilisatrice_id"] = ids["fatou"]
                # (amitié, publications visibles, publications réservées, cadenas sur les contacts)
                attendu = {
                    "jeanne": ("amies", 4, 0, 0), "aminata": ("amies", 4, 0, 0),
                    "priya": ("amies", 4, 1, 0), "ines": ("amies", 4, 1, 0),
                    "elena": ("envoyee", 4, 0, 0), "nour": (None, 4, 0, 0),
                    "mei": (None, 3, 0, 1), "alice": (None, 3, 0, 1),
                    "lucie": ("recue", 3, 0, 1),
                }
                for image, cas in attendu.items():
                    page = client.get(f"/profil/{ids[image]}").text
                    self.assertEqual((
                        amitie.etat(ids["fatou"], ids[image]), page.count("data-publication="),
                        page.count("Réservée aux amies</span>"), page.count("contact verrouille"),
                    ), cas, image)
                self.assertEqual(amitie.compter_nouvelles(ids["fatou"]), 1)
                # Personne n'a aimé ou commenté une publication qu'elle ne peut pas voir.
                for table, colonne in (("aime", "utilisatrice_id"), ("commentaire", "auteur_id")):
                    for ligne in get_db().execute(
                        f"SELECT {table}.{colonne} AS qui, post.auteur_id AS autrice FROM {table} "
                        "JOIN post ON post.id = post_id JOIN utilisatrice ON utilisatrice.id = post.auteur_id "
                        f"WHERE {visibilite.POST_RESERVE}"
                    ).fetchall():
                        self.assertTrue(visibilite.sont_amies(ligne["qui"], ligne["autrice"]))


if __name__ == "__main__":
    unittest.main()
