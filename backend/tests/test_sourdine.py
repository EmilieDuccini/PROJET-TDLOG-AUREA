"""La page « Profils en sourdine » : Zoé a mis Ines en sourdine."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import init_db
from modeles import moderation, utilisatrice


class TestSourdine(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "s.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.zoe, self.ines = [
            utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x") for nom in ("Zoe", "Ines")
        ]
        moderation.mettre_en_sourdine(self.zoe, self.ines)

    def client(self, qui):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = qui
        return client

    def test_je_retrouve_qui_est_en_sourdine(self):
        client = self.client(self.zoe)
        self.assertIn("Profils en sourdine (1)", client.get("/profil").text)
        self.assertIn(f'href="/profil/{self.ines}"', client.get("/profil/sourdine").text)

    def test_retirer_la_sort_de_la_liste(self):
        client = self.client(self.zoe)
        client.delete(f"/api/utilisatrices/{self.ines}/sourdine")
        self.assertIn("mis personne en sourdine", client.get("/profil/sourdine").text)

    def test_l_autre_ne_sait_rien(self):
        client = self.client(self.ines)
        self.assertIn("mis personne en sourdine", client.get("/profil/sourdine").text)
        self.assertNotIn("Profils en sourdine", client.get(f"/profil/{self.zoe}").text)

    def test_il_faut_etre_connectee(self):
        self.assertEqual(self.app.test_client().get("/profil/sourdine").location, "/connexion")


if __name__ == "__main__":
    unittest.main()
