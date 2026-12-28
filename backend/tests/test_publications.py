"""Tests des publications avec photo, sauvegardes, signalements et sourdines. À lancer depuis backend/ : python -m unittest discover tests"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

DOSSIER = tempfile.TemporaryDirectory()
os.environ["DATABASE"] = str(Path(DOSSIER.name) / "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from db import get_db  # noqa: E402
from modeles import post, utilisatrice  # noqa: E402

JPEG = b"\xff\xd8\xff" + b"0" * 200


class TestPublications(unittest.TestCase):
    def setUp(self):
        self.photos = tempfile.TemporaryDirectory()
        self.addCleanup(self.photos.cleanup)
        self.app = create_app()
        self.app.config["UPLOADS"] = self.photos.name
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

    def publier(self, client, contenu="", photo=None):
        donnees = {"contenu": contenu}
        if photo is not None:
            donnees["photo"] = (io.BytesIO(photo), "photo.jpg")
        return client.post("/api/posts", data=donnees, content_type="multipart/form-data")

    def fil(self, client):
        return client.get("/api/posts").get_json()["posts"]

    def test_publication_avec_photo_et_texte(self):
        client = self.client(self.camille)
        reponse = self.publier(client, "Vue du chantier", JPEG)
        self.assertEqual(reponse.status_code, 201)
        publication = self.fil(client)[0]
        self.assertEqual(publication["contenu"], "Vue du chantier")
        self.assertTrue(publication["avec_photo"])
        self.assertTrue(publication["photo"].startswith("/photos/"))
        self.assertEqual(len(list(Path(self.photos.name).iterdir())), 1)

    def test_publication_texte_seul_et_photo_seule(self):
        client = self.client(self.camille)
        self.assertEqual(self.publier(client, "Bonjour").status_code, 201)
        self.assertEqual(self.publier(client, "", JPEG).status_code, 201)
        textes = {p["contenu"]: p["photo"] for p in self.fil(client)}
        self.assertIsNone(textes["Bonjour"])
        self.assertIsNotNone(textes[""])

    def test_publication_vide_ou_fichier_invalide_refuses(self):
        client = self.client(self.camille)
        self.assertEqual(self.publier(client, "   ").status_code, 400)
        self.assertEqual(self.publier(client, "x", b"pas une image").status_code, 400)
        self.assertEqual(self.fil(client), [])

    def test_publication_demande_la_connexion(self):
        reponse = self.publier(self.app.test_client(), "Bonjour")
        self.assertEqual(reponse.status_code, 401)

    def test_supprimer_efface_le_fichier(self):
        client = self.client(self.camille)
        self.publier(client, "", JPEG)
        identifiant = self.fil(client)[0]["id"]
        self.assertEqual(client.post(f"/api/posts/{identifiant}/supprimer").status_code, 200)
        self.assertEqual(list(Path(self.photos.name).iterdir()), [])

    def test_sauvegarde_puis_retrait(self):
        with self.app.app_context():
            identifiant = post.creer(self.camille, "Bonjour")
        client = self.client(self.ines)
        self.assertFalse(self.fil(client)[0]["enregistre_par_moi"])
        self.assertEqual(client.put(f"/api/posts/{identifiant}/sauvegarde").status_code, 200)
        self.assertTrue(self.fil(client)[0]["enregistre_par_moi"])
        self.assertFalse(self.fil(self.client(self.camille))[0]["enregistre_par_moi"])
        client.delete(f"/api/posts/{identifiant}/sauvegarde")
        self.assertFalse(self.fil(client)[0]["enregistre_par_moi"])

    def test_sauvegarde_publication_inconnue(self):
        reponse = self.client(self.ines).put("/api/posts/999/sauvegarde")
        self.assertEqual(reponse.status_code, 404)

    def test_signalement(self):
        with self.app.app_context():
            identifiant = post.creer(self.camille, "Bonjour")
        client = self.client(self.ines)
        adresse = f"/api/posts/{identifiant}/signaler"
        self.assertEqual(client.post(adresse, json={"motif": "spam"}).status_code, 201)
        self.assertEqual(client.post(adresse, json={"motif": "autre"}).status_code, 201)
        with self.app.app_context():
            n = get_db().execute("SELECT COUNT(*) AS n FROM signalement").fetchone()["n"]
        self.assertEqual(n, 1)
        self.assertEqual(client.post(adresse, json={"motif": "inventé"}).status_code, 400)
        self.assertEqual(client.post(adresse, json={}).status_code, 400)

    def test_signaler_sa_propre_publication_est_refuse(self):
        with self.app.app_context():
            identifiant = post.creer(self.camille, "Bonjour")
        reponse = self.client(self.camille).post(
            f"/api/posts/{identifiant}/signaler", json={"motif": "spam"}
        )
        self.assertEqual(reponse.status_code, 400)

    def test_sourdine_masque_puis_rend_les_publications(self):
        with self.app.app_context():
            post.creer(self.camille, "De Camille")
            post.creer(self.ines, "D'Inès")
        client = self.client(self.ines)
        self.assertEqual(len(self.fil(client)), 2)
        self.assertEqual(client.put(f"/api/utilisatrices/{self.camille}/sourdine").status_code, 200)
        self.assertEqual([p["contenu"] for p in self.fil(client)], ["D'Inès"])
        self.assertEqual(len(self.fil(self.client(self.camille))), 2)
        client.delete(f"/api/utilisatrices/{self.camille}/sourdine")
        self.assertEqual(len(self.fil(client)), 2)

    def test_sourdine_limites(self):
        client = self.client(self.ines)
        self.assertEqual(client.put(f"/api/utilisatrices/{self.ines}/sourdine").status_code, 400)
        self.assertEqual(client.put("/api/utilisatrices/999/sourdine").status_code, 404)
        self.assertEqual(self.app.test_client().put("/api/utilisatrices/1/sourdine").status_code, 401)

    def test_pagination_avec_sourdine(self):
        with self.app.app_context():
            for i in range(12):
                post.creer(self.camille if i % 2 else self.ines, f"Post {i}")
        client = self.client(self.ines)
        client.put(f"/api/utilisatrices/{self.camille}/sourdine")
        vus, curseur = [], None
        while True:
            adresse = "/api/posts" if curseur is None else f"/api/posts?avant={curseur}"
            page = client.get(adresse).get_json()
            vus += [p["contenu"] for p in page["posts"]]
            curseur = page["suivant"]
            if curseur is None:
                break
        self.assertEqual(len(vus), 6)
        self.assertTrue(all(int(t.split()[1]) % 2 == 0 for t in vus))

    def test_page_publier(self):
        self.assertEqual(self.app.test_client().get("/publier").status_code, 302)


if __name__ == "__main__":
    unittest.main()
