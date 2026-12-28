"""Qui voit quoi : Zoé publie, Amie est son amie, Ines ne l'est pas."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import amitie, contact, evenement, moderation, post, utilisatrice, vetement, visibilite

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

    def test_profil_toujours_public(self):
        post.creer(self.zoe, "Journal", visibilite="amies")
        post.creer(self.zoe, "Bonjour")
        evenement_id = post.creer(self.zoe, "Venez", evenement=EVENEMENT)
        ines = self.client(self.ines)
        page = ines.get(f"/profil/{self.zoe}").text
        for visible in ("Bonjour", EVENEMENT["titre"], "Zoe@enpc.fr"):
            self.assertIn(visible, page)
        self.assertNotIn("Journal", page)
        self.assertIn(evenement_id, self.fil(self.ines))
        self.assertIn("Zoe", [p["auteur"] for p in ines.get("/api/recherche?q=zoe").json["profils"]])
        self.assertNotIn("Compte p", self.client(self.zoe).get("/profil").text)

    def test_ancien_compte_prive_ne_devoile_rien(self):
        classique = post.creer(self.zoe, "Journal")
        anonyme = post.creer(self.zoe, "Chut", anonyme=True)
        evenement_id = post.creer(self.zoe, "Venez", evenement=EVENEMENT)
        de_ines = post.creer(self.ines, "Inès")
        self.vetement()
        connexion = get_db()
        connexion.execute("ALTER TABLE utilisatrice ADD COLUMN prive INTEGER NOT NULL DEFAULT 0")
        connexion.execute("UPDATE utilisatrice SET prive = 1 WHERE id = ?", (self.zoe,))
        connexion.commit()
        init_db()
        self.assertEqual(self.fil(self.ines), {anonyme, evenement_id, de_ines})
        self.assertEqual(self.fil(self.amie), {classique, anonyme, evenement_id, de_ines})
        page = self.client(self.ines).get(f"/profil/{self.zoe}").text
        self.assertNotIn("Robe secr", page)
        self.assertNotIn("Zoe@enpc.fr", page)
        # Son choix suivant est respecté : la reprise ne se fait qu'une fois.
        post.changer_visibilite(classique, self.zoe, "toutes")
        init_db()
        self.assertIn(classique, self.fil(self.ines))

    def test_anonyme_toujours_publique_et_jamais_attribuee(self):
        reponse = self.client(self.zoe).post(
            "/api/posts", data={"contenu": "Chut", "anonyme": "1", "visibilite": "amies"})
        identifiant = reponse.json["id"]
        self.assertEqual(self.fil(self.ines), {identifiant})
        self.assertFalse(self.client(self.amie).get(f"/api/posts/{identifiant}").json["reservee"])
        self.assertEqual(self.fil(self.amie, "?amies=1"), set())
        self.assertEqual(self.client(self.zoe).put(
            f"/api/posts/{identifiant}/visibilite", json={"visibilite": "amies"}).status_code, 404)

    def test_enregistrees_pour_moi_seule(self):
        reservee = post.creer(self.zoe, "Message secret", visibilite="amies")
        publique = post.creer(self.ines, "Bonjour")
        evenement_id = post.creer(self.ines, "Venez", evenement=EVENEMENT)
        amie = self.client(self.amie)
        self.assertIn("Aucune publication enregistrée", amie.get("/profil").text)
        for identifiant in (publique, reservee, evenement_id):
            self.assertEqual(amie.put(f"/api/posts/{identifiant}/sauvegarde").status_code, 200)

        def enregistrees():
            return [ligne["id"] for ligne in post.lister_enregistrees(self.amie)]

        # La dernière enregistrée en premier, quelle que soit la date de publication.
        self.assertEqual(enregistrees(), [evenement_id, reservee, publique])
        page = amie.get("/profil").text
        self.assertIn('id="onglet-enregistrees"', page)
        for texte in ("Message secret", "Bonjour", EVENEMENT["titre"]):
            self.assertIn(texte, page)
        # Chez les autres : ni l'onglet, ni la liste, même pour une amie.
        for qui in (self.zoe, self.ines):
            page = self.client(qui).get(f"/profil/{self.amie}").text
            self.assertNotIn("enregistree", page)
            self.assertNotIn("data-publication", page)
        self.assertNotIn("enregistree", amie.get(f"/profil/{self.zoe}").text)
        self.assertEqual(post.lister_enregistrees(self.ines), [])
        # Une publication qu'on n'a plus le droit de voir disparaît, comme celles mises en sourdine.
        amitie.retirer(self.zoe, self.amie)
        self.assertEqual(enregistrees(), [evenement_id, publique])
        self.assertNotIn("Message secret", amie.get("/profil").text)
        amie.delete(f"/api/posts/{publique}/sauvegarde")
        self.assertEqual(enregistrees(), [evenement_id])
        amie.put(f"/api/utilisatrices/{self.ines}/sourdine")
        self.assertEqual(enregistrees(), [])
        amie.delete(f"/api/utilisatrices/{self.ines}/sourdine")
        post.supprimer(evenement_id, self.ines)
        self.assertEqual(enregistrees(), [])

    def test_filtre_du_fil(self):
        de_zoe = post.creer(self.zoe, "Zoé")
        de_ines = post.creer(self.ines, "Inès")
        self.assertEqual(self.fil(self.amie), {de_zoe, de_ines})
        self.assertEqual(self.fil(self.amie, "?amies=1"), {de_zoe})
        self.assertEqual(self.fil(self.ines, "?amies=1"), set())

    def test_evenements_ou_vont_mes_amies(self):
        avec_amie, sans_amie, passe = [
            post.creer(self.ines, "", evenement={**EVENEMENT, "date_evenement": date})
            for date in ("2099-06-01 12:00", "2099-06-02 12:00", "2020-06-01 12:00")
        ]
        evenement.participer(avec_amie, self.amie)
        evenement.participer(passe, self.amie)
        # Ni moi, ni une inconnue, ni une demande sans réponse ne comptent.
        evenement.participer(sans_amie, self.zoe)
        evenement.participer(sans_amie, self.ines)
        amitie.choisir(self.ines, self.zoe, "amie")

        def lister(qui, genre="mes-amies"):
            reponse = self.client(qui).get(f"/api/evenements?genre={genre}").json["posts"]
            return {p["id"]: p["evenement"]["amies"] for p in reponse}

        self.assertEqual(lister(self.zoe), {avec_amie: ["Amie"]})
        self.assertEqual(lister(self.amie), {sans_amie: ["Zoe"]})
        self.assertEqual(lister(self.ines), {})
        self.assertEqual(lister(self.ines, ""), {avec_amie: [], sans_amie: []})
        moderation.mettre_en_sourdine(self.zoe, self.amie)
        self.assertEqual(lister(self.zoe), {})
        moderation.retirer_sourdine(self.zoe, self.amie)
        amitie.retirer(self.zoe, self.amie)
        self.assertEqual(lister(self.zoe), {})
        self.assertEqual(lister(self.zoe, ""), {avec_amie: [], sans_amie: []})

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
        vetement.changer_visibilite(identifiant, self.zoe, "amies")
        self.assertEqual(amie.get(f"/garde-robe/{identifiant}").status_code, 200)

    def test_ancienne_base(self):
        """Une base d'avant : tout reste public, sauf les numéros déjà donnés."""
        contact.ajouter(self.zoe, "telephone", "06 39 98 00 01", "toutes")
        contact.ajouter(self.zoe, "instagram", "zoe.demo")
        identifiant = post.creer(self.zoe, "Ancien")
        connexion = get_db()
        for table, colonne in (("contact", "visibilite"), ("post", "visibilite"),
                               ("vetement", "visibilite")):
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
