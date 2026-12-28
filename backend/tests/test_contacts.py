import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import init_db
from modeles import contact, utilisatrice


class TestContacts(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config["DATABASE"] = str(Path(dossier.name) / "c.db")
        with self.app.app_context():
            init_db()
            self.zoe, self.ines = [
                utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x") for nom in ("zoe", "ines")
            ]

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def ajouter(self, client, type_contact, valeur):
        return client.post("/api/contacts", json={"type": type_contact, "valeur": valeur}).status_code

    def lister(self, qui):
        with self.app.app_context():
            return [(ligne["type"], ligne["valeur"]) for ligne in contact.lister(qui)]

    def test_plusieurs_contacts_visibles_par_les_autres(self):
        zoe, ines = self.client(self.zoe), self.client(self.ines)
        self.assertIn('data-copier="zoe@enpc.fr"', ines.get(f"/profil/{self.zoe}").text)
        self.assertEqual(self.ajouter(zoe, "instagram", " @zoe.demo "), 201)
        self.assertEqual(self.ajouter(zoe, "telephone", "06 39 98 00 01"), 201)
        self.assertEqual(self.ajouter(zoe, "telephone", "06 39 98 00 01"), 201)
        self.assertEqual(self.lister(self.zoe), [("instagram", "zoe.demo"), ("telephone", "06 39 98 00 01")])
        page = ines.get(f"/profil/{self.zoe}").text
        self.assertIn('data-copier="zoe.demo"', page)
        self.assertIn('data-copier="06 39 98 00 01"', page)
        self.assertNotIn("zoe@enpc.fr", page)
        self.assertNotIn("data-supprimer-contact", page)
        self.assertLess(page.index('class="contacts"'), page.index('class="profil-infos"'))

    def test_menu_dans_l_ordre(self):
        page = self.client(self.zoe).get("/profil").text
        self.assertLess(page.index('"code": "telephone"'), page.index('"code": "autre"'))

    def test_refus(self):
        zoe = self.client(self.zoe)
        for type_contact, valeur in (("pigeon", "x"), ("telephone", "abc"), ("email", "zoe"),
                                     ("snapchat", " @ "), ("autre", "x" * 101), ("autre", 3), ([], "x")):
            self.assertEqual(self.ajouter(zoe, type_contact, valeur), 400)
        for rang in range(9):
            code = self.ajouter(zoe, "autre", f"contact {rang}")
        self.assertEqual((code, len(self.lister(self.zoe))), (400, 8))
        self.assertEqual(self.ajouter(self.app.test_client(), "autre", "x"), 401)

    def test_on_ne_supprime_que_les_siens(self):
        zoe, ines = self.client(self.zoe), self.client(self.ines)
        self.ajouter(zoe, "snapchat", "zoe")
        self.assertEqual(ines.delete("/api/contacts/1").status_code, 404)
        self.assertEqual(zoe.delete("/api/contacts/1").status_code, 200)
        self.assertEqual(self.lister(self.zoe), [])


if __name__ == "__main__":
    unittest.main()
