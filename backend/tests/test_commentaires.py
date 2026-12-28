"""Tests des commentaires. À lancer depuis backend/ : python -m unittest discover tests"""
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


class TestCommentaires(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        with self.app.app_context():
            get_db().execute("DELETE FROM utilisatrice")
            get_db().commit()
            self.camille = utilisatrice.creer("Camille Roux", "ENPC", "camille@enpc.fr", "x")
            self.ines = utilisatrice.creer("Inès Martin", "ENPC", "ines@enpc.fr", "x")
            self.post = post.creer(self.camille, "Bonjour")
        self.adresse = f"/api/posts/{self.post}/commentaires"

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def compteur(self, client):
        return client.get("/api/posts").get_json()["posts"][0]["commentaires"]

    def test_ajouter_et_lire(self):
        camille, ines = self.client(self.camille), self.client(self.ines)
        reponse = ines.post(self.adresse, json={"contenu": "  Bravo !  "})
        self.assertEqual(reponse.status_code, 201)
        camille.post(self.adresse, json={"contenu": "Merci"})
        lus = camille.get(self.adresse).get_json()["commentaires"]
        self.assertEqual(
            [(c["auteur"], c["contenu"], c["a_moi"]) for c in lus],
            [("Inès Martin", "Bravo !", False), ("Camille Roux", "Merci", True)],
        )
        self.assertEqual(self.compteur(camille), 2)

    def test_contenu_invalide(self):
        client = self.client(self.camille)
        for corps in ({"contenu": "   "}, {"contenu": 12}, {}, [], {"contenu": "a" * 301}):
            with self.subTest(corps=corps):
                self.assertEqual(client.post(self.adresse, json=corps).status_code, 400)
        self.assertEqual(client.post(self.adresse, data="texte").status_code, 400)
        self.assertEqual(client.post(self.adresse, json={"contenu": "a" * 300}).status_code, 201)

    def test_seule_l_autrice_supprime(self):
        camille, ines = self.client(self.camille), self.client(self.ines)
        identifiant = ines.post(self.adresse, json={"contenu": "Bravo"}).get_json()["id"]
        self.assertEqual(camille.delete(f"/api/commentaires/{identifiant}").status_code, 404)
        self.assertEqual(self.compteur(camille), 1)
        self.assertEqual(ines.delete(f"/api/commentaires/{identifiant}").status_code, 200)
        self.assertEqual(self.compteur(camille), 0)

    def test_refus(self):
        anonyme = self.app.test_client()
        self.assertEqual(anonyme.get(self.adresse).status_code, 401)
        self.assertEqual(anonyme.post(self.adresse, json={"contenu": "x"}).status_code, 401)
        self.assertEqual(anonyme.delete("/api/commentaires/1").status_code, 401)
        client = self.client(self.camille)
        self.assertEqual(client.get("/api/posts/999999/commentaires").status_code, 404)
        self.assertEqual(
            client.post("/api/posts/999999/commentaires", json={"contenu": "x"}).status_code, 404
        )

    def test_supprimer_un_post_commente(self):
        client = self.client(self.camille)
        client.post(self.adresse, json={"contenu": "Bravo"})
        self.assertEqual(client.post(f"/api/posts/{self.post}/supprimer").status_code, 200)
        with self.app.app_context():
            self.assertEqual(get_db().execute("SELECT COUNT(*) FROM commentaire").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
