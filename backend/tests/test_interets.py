import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import utilisatrice
from modeles.catalogue import QUESTIONS, choix_de
from modeles.interet import cle_de


class TestInterets(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config["DATABASE"] = str(Path(dossier.name) / "i.db")
        with self.app.app_context():
            init_db()
            self.ids = [
                utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x") for nom in ("Zoé", "Inès")
            ]
        self.zoe, self.ines = [self.client(i) for i in self.ids]

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def compter(self, requete):
        with self.app.app_context():
            return get_db().execute(requete).fetchone()[0]

    def test_catalogue_sans_doublon(self):
        for categorie in QUESTIONS:
            cles = [cle_de(nom) for nom in choix_de(categorie)]
            self.assertEqual(len(cles), len(set(cles)), categorie)
        total = self.compter("SELECT COUNT(*) FROM interet")
        with self.app.app_context():
            init_db()
        self.assertEqual(self.compter("SELECT COUNT(*) FROM interet"), total)

    def test_premiere_visite(self):
        self.assertEqual(self.zoe.get("/rencontres").location, "/rencontres/photos")
        self.zoe.post("/rencontres/photos/suite")
        self.assertEqual(self.zoe.get("/rencontres").location, "/interets")
        self.assertIn('data-premiere="oui"', self.zoe.get("/interets").text)
        self.zoe.put("/api/interets/sport", json={"choix": []})
        self.assertIn('href="/interets"', self.zoe.get("/profil").text)
        self.assertIn('data-depart="0"', self.zoe.get("/interets").text)
        self.zoe.put("/api/interets/recherche", json={"choix": []})
        self.assertIn('data-depart="2"', self.zoe.get("/interets").text)
        self.zoe.post("/api/interets/passer")
        self.assertEqual(self.zoe.get("/rencontres").status_code, 200)
        self.assertEqual(self.ines.get("/rencontres").status_code, 302)

    def test_reponses_et_gouts_communs(self):
        reponse = {"choix": ["Fantasy", "Inventé"], "libres": ["  Annie   Ernaux ", "poesie", "<b>x</b>"], "importance": 9}
        self.assertEqual(self.zoe.put("/api/interets/litterature", json=reponse).status_code, 200)
        page = self.zoe.get("/profil").text
        for nom in ("Fantasy", "Annie Ernaux", "Poésie", "&lt;b&gt;x"):
            self.assertIn(nom, page)
        self.assertNotIn("Inventé", page)
        self.assertNotIn("en commun", page)
        self.ines.put("/api/interets/litterature", json={"libres": ["annie ernaux"], "importance": 99})
        self.assertEqual(self.ines.get(f"/profil/{self.ids[0]}").text.count("(en commun)"), 1)
        self.assertEqual(self.compter("SELECT COUNT(*) FROM interet WHERE cle = 'annie ernaux'"), 1)
        self.assertEqual(self.compter("SELECT COUNT(*) FROM question_vue WHERE importance IS NOT NULL"), 1)
        self.assertNotIn("Annie Ernaux", self.client(self.ids[1]).get("/interets?question=film").text)

    def test_modifier_enleve_les_anciens(self):
        self.zoe.put("/api/interets/sport", json={"choix": ["Yoga"], "libres": ["Mon club"]})
        self.zoe.put("/api/interets/sport", json={"choix": ["Judo"]})
        page = self.zoe.get("/profil").text
        self.assertIn("Judo", page)
        self.assertNotIn("Mon club", page)
        self.assertEqual(self.compter("SELECT COUNT(*) FROM interet WHERE propose = 0"), 0)
        self.assertEqual(self.compter("SELECT COUNT(*) FROM interet WHERE nom = 'Yoga'"), 1)

    def test_refus(self):
        self.assertEqual(self.zoe.put("/api/interets/inconnu", json={}).status_code, 404)
        self.assertEqual(self.zoe.put("/api/interets/sport", json=[1]).status_code, 400)
        self.assertEqual(self.zoe.put("/api/interets/sport", json={"choix": 3, "libres": [1, None]}).status_code, 200)
        self.zoe.put("/api/interets/sport", json={"libres": [f"club {i}" for i in range(30)]})
        self.assertEqual(self.compter("SELECT COUNT(*) FROM gout"), 10)
        visiteuse = self.app.test_client()
        self.assertEqual(visiteuse.put("/api/interets/sport", json={}).status_code, 401)
        self.assertEqual(visiteuse.get("/rencontres").status_code, 302)


if __name__ == "__main__":
    unittest.main()
