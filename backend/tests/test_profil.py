"""Tests du profil. À lancer depuis backend/ : python -m unittest discover tests"""
import io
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
from modeles import post, utilisatrice, vetement  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0 fausse image"


class TestProfil(unittest.TestCase):
    def setUp(self):
        photos = tempfile.TemporaryDirectory()
        self.addCleanup(photos.cleanup)
        self.photos = Path(photos.name)
        self.app = create_app()
        self.app.config["UPLOADS"] = photos.name
        with self.app.app_context():
            get_db().execute("DELETE FROM utilisatrice")
            get_db().commit()
            self.camille = utilisatrice.creer("Camille Roux", "ENPC", "camille@enpc.fr", "x")
            self.ines = utilisatrice.creer("Inès Martin", "ENPC", "ines@enpc.fr", "x")

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def envoyer(self, client, contenu=JPEG):
        return client.post("/api/profil/photo", data={"photo": (io.BytesIO(contenu), "a.jpg")})

    def test_photo_visible_partout_puis_retiree(self):
        camille, ines = self.client(self.camille), self.client(self.ines)
        with self.app.app_context():
            identifiant = post.creer(self.camille, "Bonjour")
        camille.post(f"/api/posts/{identifiant}/commentaires", json={"contenu": "x"})
        adresse = self.envoyer(camille).get_json()["photo"]
        with ines.get(adresse) as reponse:
            self.assertEqual((reponse.data, reponse.mimetype), (JPEG, "image/jpeg"))
        self.assertIn(adresse, ines.get(f"/profil/{self.camille}").text)
        self.assertEqual(ines.get("/api/posts").get_json()["posts"][0]["photo_profil"], adresse)
        commentaires = ines.get(f"/api/posts/{identifiant}/commentaires").get_json()["commentaires"]
        self.assertEqual(commentaires[0]["photo_profil"], adresse)
        camille.delete("/api/profil/photo")
        self.assertEqual(list(self.photos.iterdir()), [])
        self.assertIsNone(ines.get("/api/posts").get_json()["posts"][0]["photo_profil"])

    def test_chaque_type_a_sa_tuile(self):
        with self.app.app_context():
            post.creer(self.camille, "Juste un texte")
            post.creer(self.camille, "Avec image", avec_photo=True)
            post.creer(self.camille, "Venez", evenement={
                "titre": "Soirée jeux", "lieu": "Champs", "date_evenement": "2027-02-03 19:00",
            })
            post.creer(self.camille, "Merci", entraide={"titre": "Une perceuse", "resolue": 1})
            post.creer(self.camille, "Un secret", anonyme=True)
        page = self.client(self.camille).get("/profil").text
        for attendu in ("tuile-texte", "tuile-photo", "tuile-evenement", "tuile-entraide",
                        "<b>3</b> févr.", "Champs", "Résolue"):
            self.assertIn(attendu, page)
        self.assertEqual(page.count("Publiée anonymement</span>"), 1)
        vue_par_ines = self.client(self.ines).get(f"/profil/{self.camille}").text
        self.assertIn("tuile-evenement", vue_par_ines)
        self.assertNotIn("Un secret", vue_par_ines)

    def test_armoire_du_profil(self):
        ines = self.client(self.ines)
        self.assertNotIn('id="armoire"', ines.get(f"/profil/{self.camille}").text)
        with self.app.app_context():
            for titre in ("Robe rouge", "Robe bleue"):
                vetement.creer(self.camille, titre, "robe", "38", "Champs", "pret")
            vetement.creer(self.ines, "Pull vert", "pull", "M", "Champs", "don")
        page = ines.get(f"/profil/{self.camille}").text
        self.assertIn('data-nombre="2 pièces"', page)
        self.assertNotIn("piece-pull", page)
        self.assertEqual(ines.get("/garde-robe").text.count('class="piece '), 15)

    def test_nouvelle_photo_remplace_l_ancienne(self):
        client = self.client(self.camille)
        self.envoyer(client)
        self.envoyer(client)
        self.assertEqual(len(list(self.photos.iterdir())), 1)

    def test_photo_refusee(self):
        client = self.client(self.camille)
        self.assertEqual(self.envoyer(client, b"<script>").status_code, 400)
        self.assertEqual(client.post("/api/profil/photo").status_code, 400)
        self.assertEqual(self.envoyer(client, JPEG + b"0" * 6 * 1024 * 1024).status_code, 413)
        self.assertEqual(self.envoyer(self.app.test_client()).status_code, 401)
        self.assertEqual(list(self.photos.iterdir()), [])

    def test_modifier_profil(self):
        client = self.client(self.camille)
        client.post("/profil/modifier", data={"description": "Vélo", "promo": "2027"})
        page = client.get("/profil").text
        self.assertIn("Vélo", page)
        self.assertIn("ENPC · promo 2027", page)
        client.post("/profil/modifier", data={"description": "Vélo", "promo": "12"})
        self.assertIn("ENPC · promo 2027", client.get("/profil").text)
        client.post("/profil/modifier", data={"description": "", "promo": ""})
        self.assertNotIn("promo 2027", client.get("/profil").text)

    def test_toutes_les_publications_sont_visibles(self):
        with self.app.app_context():
            identifiants = [post.creer(self.camille, f"Publication {i}") for i in range(35)]
        ines = self.client(self.ines)
        self.assertEqual(ines.get(f"/profil/{self.camille}").text.count("data-publication="), 35)
        publication = ines.get(f"/api/posts/{identifiants[0]}").get_json()
        self.assertEqual(publication["contenu"], "Publication 0")
        self.assertEqual(ines.get("/api/posts/999999").status_code, 404)
        self.assertEqual(self.app.test_client().get("/api/posts/1").status_code, 401)


if __name__ == "__main__":
    unittest.main()
