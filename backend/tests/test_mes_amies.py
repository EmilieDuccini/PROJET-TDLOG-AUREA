"""Les amies sur le profil : Zoé et Amie sont amies, Ines a demandé Zoé."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import init_db
from modeles import amitie, utilisatrice


class TestMesAmies(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "a.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.zoe, self.amie, self.ines = [
            utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x") for nom in ("Zoe", "Amie", "Ines")
        ]
        amitie.choisir(self.zoe, self.amie, "amie")
        amitie.choisir(self.amie, self.zoe, "amie")
        amitie.choisir(self.ines, self.zoe, "amie")

    def page(self, qui, adresse="/profil"):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = qui
        return client.get(adresse).text

    def test_mes_amies_sont_sur_mon_profil(self):
        page = self.page(self.zoe)
        self.assertIn("1 amie<", page)
        self.assertIn(f'class="ligne-amie" href="/profil/{self.amie}"', page)
        self.assertIn("ma demande reçue", page)

    def test_sans_amie(self):
        page = self.page(self.ines)
        self.assertIn("0 amie<", page)
        self.assertNotIn("demande reçue", page)

    def test_une_inconnue_voit_le_nombre_mais_pas_les_noms(self):
        page = self.page(self.ines, f"/profil/{self.zoe}")
        self.assertIn("1 amie<", page)
        self.assertNotIn("ligne-amie", page)
        self.assertNotIn(f"/profil/{self.amie}", page)

    def test_une_amie_voit_la_liste_mais_pas_les_demandes(self):
        page = self.page(self.amie, f"/profil/{self.zoe}")
        self.assertIn("Amie (toi)", page)
        self.assertNotIn("demande reçue", page)


if __name__ == "__main__":
    unittest.main()
