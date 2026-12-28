"""Qui voit quoi : Zoé publie, Amie est son amie, Ines ne l'est pas."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import amitie, contact, post, utilisatrice, vetement, visibilite

EVENEMENT = {"titre": "Pique-nique", "lieu": "Parc", "date_evenement": "2099-06-01 12:00",
             "officiel": False, "organisateur": None, "avec_bouton": True}


class TestVisibilite(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "v.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.zoe, self.amie, self.ines = [
            utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x") for nom in ("Zoe", "Amie", "Ines")
        ]
        amitie.choisir(self.zoe, self.amie, "amie")
        amitie.choisir(self.amie, self.zoe, "amie")

    def client(self, qui):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = qui
        return client

    def fil(self, qui, suite=""):
        return {p["id"] for p in self.client(qui).get(f"/api/posts{suite}").json["posts"]}

    def vetement(self, choix="toutes"):
        vetement.creer(self.zoe, "Robe secrète", "robe", "M", "Champs", "don", visibilite=choix)
        return get_db().execute("SELECT MAX(id) AS id FROM vetement").fetchone()["id"]

    def test_publication_reservee_partout(self):
        identifiant = post.creer(self.zoe, "Message secret", visibilite="amies")
        adresse = f"/api/posts/{identifiant}"
        self.assertEqual(self.fil(self.zoe), {identifiant})
        self.assertEqual(self.fil(self.amie), {identifiant})
        self.assertEqual(self.fil(self.ines), set())
        for qui, code in ((self.zoe, 200), (self.amie, 200), (self.ines, 404)):
            client = self.client(qui)
            self.assertEqual(client.get(adresse).status_code, code)
            self.assertEqual(client.get(f"/publication/{identifiant}").status_code, code)
            self.assertEqual(client.put(f"{adresse}/aime").status_code, code)
            self.assertEqual(client.put(f"{adresse}/sauvegarde").status_code, code)
            self.assertEqual(client.get(f"{adresse}/commentaires").status_code, code)
            trouvees = client.get("/api/recherche?q=secret").json["publications"]
            self.assertEqual(len(trouvees), int(code == 200))
        ines = self.client(self.ines)
        self.assertEqual(ines.post(f"{adresse}/commentaires", json={"contenu": "Coucou"}).status_code, 404)
        self.assertEqual(ines.post(f"{adresse}/signaler", json={"motif": "spam"}).status_code, 404)
        self.assertNotIn("Message secret", ines.get(f"/profil/{self.zoe}").text)
        self.assertIn("Message secret", self.client(self.amie).get(f"/profil/{self.zoe}").text)

    def test_vetement_reserve_partout(self):
        identifiant = self.vetement("amies")
        for qui, code in ((self.zoe, 200), (self.amie, 200), (self.ines, 404)):
            client = self.client(qui)
            self.assertEqual(client.get(f"/garde-robe/{identifiant}").status_code, code)
            self.assertEqual(len(client.get("/api/recherche?q=secrete").json["vetements"]), int(code == 200))
        self.assertEqual(self.client(self.ines).get("/api/vetements").json["vetements"], [])
        self.assertEqual(sum(vetement.compter_par_categorie(self.ines).values()), 0)
        self.assertNotIn("Robe secr", self.client(self.ines).get(f"/profil/{self.zoe}").text)
        adresse = f"/api/vetements/{identifiant}/demandes"
        self.assertEqual(self.client(self.ines).post(adresse, json={}).status_code, 404)

    def test_compte_prive_garde_les_rencontres_ouvertes(self):
        classique = post.creer(self.zoe, "Journal")
        evenement = post.creer(self.zoe, "Venez", evenement=EVENEMENT)
        self.vetement()
        zoe = self.client(self.zoe)
        self.assertEqual(zoe.put("/api/profil/confidentialite", json={"prive": True}).status_code, 200)
        self.assertEqual(zoe.put("/api/profil/confidentialite", json={"prive": "oui"}).status_code, 400)
        self.assertEqual(self.fil(self.ines), {evenement})
        self.assertEqual(self.fil(self.amie), {classique, evenement})
        page = self.client(self.ines).get(f"/profil/{self.zoe}").text
        self.assertIn("Le compte de Zoe est privé", page)
        self.assertNotIn("Journal", page)
        self.assertNotIn("Zoe@enpc.fr", page)
        self.assertIn("Zoe", [p["auteur"] for p in
                              self.client(self.ines).get("/api/recherche?q=zoe").json["profils"]])
        zoe.put("/api/profil/confidentialite", json={"prive": False})
        self.assertEqual(self.fil(self.ines), {classique, evenement})

    def test_anonyme_toujours_publique_et_jamais_attribuee(self):
        utilisatrice.rendre_prive(self.zoe, True)
        reponse = self.client(self.zoe).post(
            "/api/posts", data={"contenu": "Chut", "anonyme": "1", "visibilite": "amies"})
        identifiant = reponse.json["id"]
        self.assertEqual(self.fil(self.ines), {identifiant})
        self.assertFalse(self.client(self.amie).get(f"/api/posts/{identifiant}").json["reservee"])
        self.assertEqual(self.fil(self.amie, "?amies=1"), set())
        self.assertEqual(self.client(self.zoe).put(
            f"/api/posts/{identifiant}/visibilite", json={"visibilite": "amies"}).status_code, 404)

    def test_filtre_du_fil(self):
        de_zoe = post.creer(self.zoe, "Zoé")
        de_ines = post.creer(self.ines, "Inès")
        self.assertEqual(self.fil(self.amie), {de_zoe, de_ines})
        self.assertEqual(self.fil(self.amie, "?amies=1"), {de_zoe})
        self.assertEqual(self.fil(self.ines, "?amies=1"), set())

    def test_seule_l_autrice_change_la_visibilite(self):
        identifiant, robe = post.creer(self.zoe, "Salut"), self.vetement()
        for adresse in (f"/api/posts/{identifiant}/visibilite", f"/api/vetements/{robe}/visibilite"):
            self.assertEqual(self.client(self.amie).put(adresse, json={"visibilite": "amies"}).status_code, 404)
            self.assertEqual(self.client(self.zoe).put(adresse, json={"visibilite": "moi"}).status_code, 400)
            self.assertEqual(self.client(self.zoe).put(adresse, json=["amies"]).status_code, 400)
            self.assertEqual(self.client(self.zoe).put(adresse, json={"visibilite": "amies"}).status_code, 200)
        self.assertEqual(self.fil(self.ines), set())
        self.assertIsNone(self.client(self.amie).get(f"/api/posts/{identifiant}").json["visibilite"])

    def test_compte_officiel_toujours_public(self):
        utilisatrice.officialiser("Zoe@enpc.fr")
        zoe = self.client(self.zoe)
        self.assertEqual(zoe.put("/api/profil/confidentialite", json={"prive": True}).status_code, 400)
        identifiant = zoe.post("/api/posts", data={"contenu": "Info", "visibilite": "amies"}).json["id"]
        self.assertEqual(self.fil(self.ines), {identifiant})
        self.assertNotIn("Devenir amies", self.client(self.ines).get(f"/profil/{self.zoe}").text)

    def test_contacts_reserves(self):
        zoe = self.client(self.zoe)
        zoe.post("/api/contacts", json={"type": "telephone", "valeur": "06 39 98 00 01"})
        zoe.post("/api/contacts", json={"type": "instagram", "valeur": "zoe.demo"})
        self.assertEqual([c["visibilite"] for c in contact.lister(self.zoe)], ["amies", "toutes"])
        page = self.client(self.ines).get(f"/profil/{self.zoe}").text
        self.assertNotIn("06 39 98 00 01", page)
        self.assertIn("Réservé à ses amies", page)
        self.assertIn('data-copier="zoe.demo"', page)
        self.assertIn('data-copier="06 39 98 00 01"', self.client(self.amie).get(f"/profil/{self.zoe}").text)
        numero = contact.lister(self.zoe)[0]["id"]
        adresse = f"/api/contacts/{numero}"
        self.assertEqual(self.client(self.ines).put(adresse, json={"visibilite": "toutes"}).status_code, 404)
        self.assertEqual(zoe.put(adresse, json={"visibilite": "toutes"}).status_code, 200)
        self.assertIn("06 39 98 00 01", self.client(self.ines).get(f"/profil/{self.zoe}").text)

    def test_retirer_une_amie(self):
        identifiant = post.creer(self.zoe, "Entre nous", visibilite="amies")
        contact.ajouter(self.zoe, "telephone", "06 39 98 00 01")
        self.assertEqual(self.client(self.zoe).delete(f"/api/amies/{self.amie}").status_code, 200)
        self.assertFalse(visibilite.sont_amies(self.zoe, self.amie))
        self.assertEqual(self.fil(self.amie), set())
        self.assertEqual(self.client(self.amie).get(f"/api/posts/{identifiant}").status_code, 404)
        self.assertNotIn("06 39 98 00 01", self.client(self.amie).get(f"/profil/{self.zoe}").text)
        # Sa demande ne revient pas me solliciter, et ne laisse pas de pastille.
        self.assertEqual(amitie.demandes_recues(self.zoe), [])
        self.assertEqual(amitie.compter_nouvelles(self.zoe), 0)
        self.assertIsNone(amitie.etat(self.zoe, self.amie))
        amitie.choisir(self.zoe, self.amie, "amie")
        self.assertTrue(visibilite.sont_amies(self.amie, self.zoe))

    def test_etat_ne_trahit_pas_un_refus(self):
        amitie.choisir(self.ines, self.zoe, "amie")
        self.assertEqual(amitie.etat(self.ines, self.zoe), "envoyee")
        self.assertEqual(amitie.etat(self.zoe, self.ines), "recue")
        amitie.choisir(self.zoe, self.ines, "passer")
        self.assertEqual(amitie.etat(self.ines, self.zoe), "envoyee")
        self.assertIn("Demande envoyée", self.client(self.ines).get(f"/profil/{self.zoe}").text)
        self.assertEqual(amitie.demandes_recues(self.zoe), [])

    def test_pret_en_cours_reste_accessible(self):
        identifiant = self.vetement()
        amie = self.client(self.ines)
        self.assertEqual(amie.post(f"/api/vetements/{identifiant}/demandes", json={}).status_code, 201)
        utilisatrice.rendre_prive(self.zoe, True)
        self.assertEqual(amie.get(f"/garde-robe/{identifiant}").status_code, 200)

    def test_ancienne_base(self):
        """Une base d'avant : tout reste public, sauf les numéros déjà donnés."""
        contact.ajouter(self.zoe, "telephone", "06 39 98 00 01", "toutes")
        contact.ajouter(self.zoe, "instagram", "zoe.demo")
        identifiant = post.creer(self.zoe, "Ancien")
        connexion = get_db()
        for table, colonne in (("contact", "visibilite"), ("post", "visibilite"),
                               ("vetement", "visibilite"), ("utilisatrice", "prive")):
            try:
                connexion.execute(f"ALTER TABLE {table} DROP COLUMN {colonne}")
            except sqlite3.OperationalError as erreur:
                self.skipTest(str(erreur))
        connexion.commit()
        init_db()
        self.assertEqual([c["visibilite"] for c in contact.lister(self.zoe)], ["amies", "toutes"])
        self.assertEqual(self.fil(self.ines), {identifiant})
        contact.changer_visibilite(contact.lister(self.zoe)[0]["id"], self.zoe, "toutes")
        init_db()
        self.assertEqual(contact.lister(self.zoe)[0]["visibilite"], "toutes")


if __name__ == "__main__":
    unittest.main()
