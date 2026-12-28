import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

import profils_demo
from app import create_app
from db import get_db, init_db
from modeles import photo_profil, utilisatrice, vetement
from modeles.catalogue import choix_de
from modeles.contact import TYPES
from routes.auth import ECOLES
from routes.contacts import verifier


class TestProfilsDemo(unittest.TestCase):
    def test_donnees_valides(self):
        for profil in profils_demo.PROFILS:
            self.assertIn(profil["ecole"], ECOLES)
            self.assertLess(len(profil["photos"]), photo_profil.PHOTOS_MAX)
            for type_contact, valeur in profil["contacts"]:
                self.assertIn(type_contact, TYPES)
                self.assertEqual(verifier(type_contact, valeur), (valeur, None))
            for categorie, (choix, _) in profil["gouts"].items():
                self.assertEqual([c for c in choix if c not in choix_de(categorie)], [], profil["nom"])
            for piece in [profil["vetement"], *profil.get("autres_vetements", [])]:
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
                profils_demo.ajouter()
                profils_demo.ajouter()
                compter = lambda table: get_db().execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                self.assertEqual((compter("utilisatrice"), compter("post")), (11, 40))
                nb_photos = sum(len(profil["photos"]) for profil in profils_demo.PROFILS)
                self.assertEqual((compter("photo_profil"), compter("rencontre")), (nb_photos, 2))
                profils_demo.supprimer()
                self.assertIsNotNone(utilisatrice.trouver_par_id(camille))
                for table in ("post", "aime", "commentaire", "contact", "gout", "evenement", "entraide", "vetement",
                              "photo_profil", "rencontre"):
                    self.assertEqual(compter(table), 0, table)
                self.assertEqual(list((Path(dossier) / "photos").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
