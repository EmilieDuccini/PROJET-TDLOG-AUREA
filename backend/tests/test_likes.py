"""Tests des likes. À lancer depuis backend/ : python -m unittest discover tests"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Base temporaire, choisie avant d'importer l'application pour ne pas toucher à aurea.db.
DOSSIER = tempfile.TemporaryDirectory()
os.environ["DATABASE"] = str(Path(DOSSIER.name) / "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from db import get_db  # noqa: E402
from modeles import post, utilisatrice  # noqa: E402


class TestLikes(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        with self.app.app_context():
            get_db().execute("DELETE FROM utilisatrice")
            get_db().commit()
            self.camille = utilisatrice.creer("Camille Roux", "ENPC", "camille@enpc.fr", "x")
            self.ines = utilisatrice.creer("Inès Martin", "ENPC", "ines@enpc.fr", "x")
            self.post = post.creer(self.camille, "Bonjour", nb_likes=10)
        self.adresse = f"/api/posts/{self.post}/aime"

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def lire(self, client):
        publication = client.get("/api/posts").get_json()["posts"][0]
        return publication["aime_par_moi"], publication["likes"]

    def test_aimer_puis_retirer(self):
        client = self.client(self.camille)
        self.assertEqual(self.lire(client), (False, 10))
        reponse = client.put(self.adresse)
        self.assertEqual(reponse.get_json(), {"aime_par_moi": True, "likes": 11})
        self.assertEqual(self.lire(client), (True, 11))
        reponse = client.delete(self.adresse)
        self.assertEqual(reponse.get_json(), {"aime_par_moi": False, "likes": 10})
        self.assertEqual(self.lire(client), (False, 10))

    def test_aimer_deux_fois_ne_compte_qu_une_fois(self):
        client = self.client(self.camille)
        client.put(self.adresse)
        self.assertEqual(client.put(self.adresse).get_json()["likes"], 11)

    def test_chacune_a_son_like(self):
        camille, ines = self.client(self.camille), self.client(self.ines)
        camille.put(self.adresse)
        self.assertEqual(self.lire(ines), (False, 11))
        ines.put(self.adresse)
        self.assertEqual(self.lire(camille), (True, 12))

    def test_refus(self):
        self.assertEqual(self.app.test_client().put(self.adresse).status_code, 401)
        self.assertEqual(self.client(999999).put(self.adresse).status_code, 401)
        self.assertEqual(self.client(self.camille).put("/api/posts/999999/aime").status_code, 404)

    def test_supprimer_un_post_aime(self):
        client = self.client(self.camille)
        client.put(self.adresse)
        self.assertEqual(client.post(f"/api/posts/{self.post}/supprimer").status_code, 200)
        with self.app.app_context():
            self.assertEqual(get_db().execute("SELECT COUNT(*) FROM aime").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
