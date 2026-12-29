import io
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db
from modeles import utilisatrice, vetement

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 200
DEMAIN = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


class TestFonctions(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        os.environ["DATABASE"] = str(Path(dossier.name) / "f.db")
        self.app = create_app()
        self.app.config["DATABASE"] = os.environ["DATABASE"]
        self.app.config["UPLOADS"] = str(Path(dossier.name) / "photos")
        with self.app.app_context():
            from db import init_db
            init_db()
            self.ids = [
                utilisatrice.creer(nom, ecole, f"{rang}@enpc.fr", "x", 2027)
                for rang, (nom, ecole) in enumerate([
                    ("Zoé Alpha", "ENPC"), ("Inès Beta", "Mines Paris"), ("Léa Gamma", "ENSTA"),
                ])
            ]
        self.zoe, self.ines, self.lea = [self.client(i) for i in self.ids]

    def client(self, identifiant):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = identifiant
        return client

    def publier(self, client, **champs):
        reponse = client.post("/api/posts", data=champs)
        self.assertEqual(reponse.status_code, 201, reponse.text)
        return reponse.get_json()["id"]

    def vetement(self, client, **champs):
        donnees = {
            "titre": "Veste de ski", "categorie": "sport", "taille": "M", "lieu": "Palaiseau",
            "mode": "pret", "photo": (io.BytesIO(JPEG), "p.jpg"), **champs,
        }
        return client.post("/api/vetements", data=donnees)

    def fil(self, client, **parametres):
        return client.get("/api/posts", query_string=parametres).get_json()["posts"]

    def test_anonymat(self):
        identifiant = self.publier(self.zoe, contenu="Un secret", anonyme="1", mentions=str(self.ids[1]))
        self.zoe.post(f"/api/posts/{identifiant}/commentaires", json={"contenu": "Je précise"})
        reponses = [
            self.ines.get("/api/posts").text,
            self.ines.get(f"/api/posts/{identifiant}").text,
            self.ines.get(f"/api/posts/{identifiant}/commentaires").text,
            self.ines.get("/api/recherche?q=secret").text,
        ]
        for texte in reponses:
            self.assertIn("nonyme", texte)
            self.assertNotIn("Alpha", texte)
            self.assertNotIn(f"/profil/{self.ids[0]}", texte)
            self.assertNotIn("ENPC", texte)
        self.assertEqual(self.ines.get("/api/recherche?q=alpha").get_json()["publications"], [])
        self.assertNotIn("Un secret", self.ines.get(f"/profil/{self.ids[0]}").text)
        self.assertIn("Un secret", self.zoe.get("/profil").text)
        self.ines.put(f"/api/utilisatrices/{self.ids[0]}/sourdine")
        self.assertEqual(len(self.fil(self.ines)), 1)
        self.assertEqual(self.zoe.post(f"/api/posts/{identifiant}/supprimer").status_code, 200)

    def test_mentions(self):
        self.publier(self.zoe, contenu="Merci @Inès Beta", mentions=f"{self.ids[1]},{self.ids[2]},999")
        self.assertEqual(self.fil(self.lea)[0]["mentions"], [
            {"nom": "Inès Beta", "profil": f"/profil/{self.ids[1]}"},
        ])

    def test_evenements(self):
        champs = {"type": "evenement", "titre": "Soirée", "lieu": "Gif", "date": f"{DEMAIN}T20:00"}
        self.assertEqual(self.zoe.post("/api/posts", data={**champs, "officiel": "1"}).status_code, 400)
        self.assertEqual(self.zoe.post("/api/posts", data={**champs, "date": "2020-01-01T10:00"}).status_code, 400)
        sans = self.publier(self.zoe, **champs)
        self.assertEqual(self.ines.put(f"/api/evenements/{sans}/participation").status_code, 400)
        with self.app.app_context():
            utilisatrice.officialiser("0@enpc.fr")
        soiree = self.publier(self.zoe, **champs, officiel="1")
        self.ines.put(f"/api/evenements/{soiree}/participation")
        self.ines.put(f"/api/evenements/{soiree}/participation")
        reponse = self.lea.put(f"/api/evenements/{soiree}/participation").get_json()
        self.assertEqual(reponse["participantes"], 2)
        reponse = self.lea.delete(f"/api/evenements/{soiree}/participation").get_json()
        self.assertEqual(reponse, {"participe": False, "participantes": 1, "seule": False, "seules": 0})
        soirees = self.lea.get("/api/evenements?genre=soirees").get_json()["posts"]
        self.assertEqual([p["id"] for p in soirees], [soiree])
        self.assertEqual(len(self.fil(self.lea)), 2)

    def test_pret(self):
        self.assertEqual(self.vetement(self.zoe, photo=(io.BytesIO(b"non"), "p.jpg")).status_code, 400)
        piece = self.vetement(self.zoe).get_json()["id"]
        self.assertEqual(self.fil(self.ines), [])
        adresse = f"/api/vetements/{piece}/demandes"
        self.assertEqual(self.zoe.post(adresse, json={"date": DEMAIN}).status_code, 400)
        self.assertEqual(self.ines.post(adresse, json={"date": "2020-01-01"}).status_code, 400)
        self.assertEqual(self.ines.post(adresse, json={"date": DEMAIN}).status_code, 201)
        self.assertEqual(self.ines.post(adresse, json={"date": DEMAIN}).status_code, 409)
        self.lea.post(adresse, json={"date": DEMAIN})
        self.assertIn('class="pastille">2<', self.zoe.get("/garde-robe").text)
        self.assertNotIn("1@enpc.fr", self.zoe.get("/garde-robe/demandes").text)
        self.assertEqual(self.ines.post("/api/demandes/1/accepter").status_code, 409)
        self.assertEqual(self.lea.post("/api/demandes/1/annuler").status_code, 404)
        self.assertEqual(self.zoe.post("/api/demandes/1/accepter").status_code, 200)
        self.assertEqual(self.zoe.post("/api/demandes/2/accepter").status_code, 409)
        self.assertIn("1@enpc.fr", self.zoe.get("/garde-robe/demandes").text)
        self.assertIn("0@enpc.fr", self.ines.get(f"/garde-robe/{piece}").text)
        self.assertEqual(self.ines.post("/api/demandes/1/annuler").status_code, 200)
        self.assertEqual(self.zoe.post("/api/demandes/2/accepter").status_code, 200)

    def test_delai_de_trois_jours(self):
        piece = self.vetement(self.zoe).get_json()["id"]
        self.ines.post(f"/api/vetements/{piece}/demandes", json={"date": DEMAIN})
        with self.app.app_context():
            get_db().execute("UPDATE demande SET date_creation = datetime('now', '-73 hours')")
            get_db().commit()
        self.assertEqual(self.zoe.post("/api/demandes/1/accepter").status_code, 409)
        self.assertIn("Sans réponse", self.ines.get("/garde-robe/demandes?onglet=envoyees").text)
        self.assertEqual(
            self.ines.post(f"/api/vetements/{piece}/demandes", json={"date": DEMAIN}).status_code, 201
        )

    def test_shotgun(self):
        piece = self.vetement(self.zoe, mode="don").get_json()["id"]
        self.assertEqual(self.ines.post(f"/api/vetements/{piece}/demandes").status_code, 201)
        self.assertEqual(self.lea.post(f"/api/vetements/{piece}/demandes").status_code, 409)
        self.assertEqual(self.lea.delete(f"/api/vetements/{piece}").status_code, 404)
        self.assertEqual(self.zoe.delete(f"/api/vetements/{piece}").status_code, 200)

    def test_garde_robe_seulement_empruntable(self):
        def vitrine(client):
            return [v["id"] for v in client.get("/api/vetements").get_json()["vetements"]]

        def armoire(identifiant):
            with self.app.app_context():
                return vetement.compter_par_categorie(identifiant)

        zoe, ines, _ = self.ids
        veste = self.vetement(self.zoe).get_json()["id"]
        robe = self.vetement(self.zoe, titre="Robe", categorie="robe", mode="don").get_json()["id"]
        self.assertEqual((vitrine(self.zoe), armoire(zoe)), ([], {}))
        self.assertIn("Veste de ski", self.zoe.get("/profil").text)
        self.assertEqual((vitrine(self.ines), armoire(ines)), ([robe, veste], {"robe": 1, "sport": 1}))
        self.lea.post(f"/api/vetements/{robe}/demandes")
        self.assertEqual((vitrine(self.ines), armoire(ines)), ([veste], {"sport": 1}))
        self.zoe.post(f"/api/vetements/{robe}/vitrine")
        self.assertEqual(vitrine(self.ines), [robe, veste])
        self.ines.put(f"/api/utilisatrices/{zoe}/sourdine")
        self.assertEqual((vitrine(self.ines), armoire(ines)), ([], {}))

    def test_filtres_et_recherche(self):
        self.vetement(self.zoe)
        self.vetement(self.zoe, titre="Robe bleue", categorie="robe", taille="38", lieu="Évry", mode="don")

        def titres(**filtres):
            reponse = self.ines.get("/api/vetements", query_string=filtres).get_json()
            return [v["titre"] for v in reponse["vetements"]]

        self.assertEqual(titres(), ["Robe bleue", "Veste de ski"])
        self.assertEqual(titres(q="VESTES de ski"), ["Veste de ski"])
        self.assertEqual(titres(lieu="evry"), ["Robe bleue"])
        self.assertEqual(titres(mode="pret", taille="M"), ["Veste de ski"])
        self.assertEqual(titres(q="%"), titres())
        self.publier(self.zoe, contenu="Je cherche une robe")
        resultat = self.ines.get("/api/recherche?q=robe").get_json()
        self.assertEqual((len(resultat["vetements"]), len(resultat["publications"])), (1, 1))
        self.assertEqual(self.ines.get("/api/recherche?q=ines").get_json()["profils"][0]["auteur"], "Inès Beta")

    def test_fleche_pour_revenir(self):
        """Une page ouverte depuis une autre a une flèche, sans texte ; un onglet du menu n'en a pas."""
        a_moi, a_elle = [self.vetement(client).get_json()["id"] for client in (self.zoe, self.ines)]
        autre = f"/profil/{self.ids[1]}"
        soiree = self.publier(self.zoe, type="evenement", titre="Quiz", lieu="Lyon", date="2099-01-10T20:00")
        self.zoe.post("/rencontres/photos/suite")
        self.zoe.put("/api/interets/recherche", json={"choix": []})
        for adresse, secours in (
            (f"/publication/{soiree}", "/fil"), (autre, "/accueil"), (f"{autre}?depuis=rencontres", "/rencontres"),
            (f"/garde-robe/{a_moi}", "/profil#garde-robe"), (f"/garde-robe/{a_elle}", "/garde-robe/vitrine"),
            ("/garde-robe/vitrine", "/garde-robe"), ("/garde-robe/demandes", "/garde-robe"),
            ("/entraide/coups-de-main", "/entraide"), ("/rencontres/amies", "/rencontres"),
            ("/recherche", "/accueil"), ("/contact", "/accueil"), ("/publication/999", "/accueil"),
        ):
            page = self.zoe.get(adresse).text
            self.assertEqual(page.count("data-revenir"), 1, adresse)
            self.assertIn(f'href="{secours}" data-revenir', page, adresse)
            self.assertIn('<i class="ti ti-arrow-left"></i></a>', page, adresse)
        for adresse in ("/accueil", "/fil", "/evenements", "/entraide", "/garde-robe", "/rencontres", "/profil"):
            self.assertNotIn("data-revenir", self.zoe.get(adresse).text, adresse)

    def test_recherche_selon_l_onglet(self):
        def page(adresse):
            return self.zoe.get(adresse).text

        for adresse, genre in (("/fil", "publications"), ("/evenements", "evenements"),
                               ("/entraide", "entraide"), ("/profil", "profils")):
            self.assertIn(f'href="/recherche?genre={genre}"', page(adresse), adresse)
            cible = page(f"/recherche?genre={genre}")
            self.assertIn(f'data-cible="{genre}"', cible)
            self.assertNotIn("data-genre=", cible)
            self.assertIn(f'href="{adresse}" data-revenir', cible)
        for adresse in ("/garde-robe", "/garde-robe/vitrine", "/garde-robe/demandes"):
            self.assertIn('href="/garde-robe/vitrine#chercher"', page(adresse), adresse)
        self.zoe.post("/rencontres/photos/suite")
        self.zoe.put("/api/interets/recherche", json={"choix": []})
        for adresse in ("/rencontres", "/rencontres/amies"):
            self.assertEqual(page(adresse).count("/recherche"), 1, adresse)  # le menu, pas de loupe
        self.assertIn('href="/recherche?genre=profils"', page("/rencontres/photos"))  # on y vient du profil
        for adresse in ("/accueil", "/recherche"):
            self.assertIn('class="bouton-rond" href="/recherche"', page(adresse), adresse)
        for adresse in ("/recherche", "/recherche?genre=nimporte"):
            self.assertIn('data-cible=""', page(adresse))
            self.assertIn('data-genre="profils"', page(adresse))

        self.publier(self.zoe, contenu="Une soirée tranquille")
        self.publier(self.zoe, type="evenement", titre="Soirée", lieu="Gif", date=f"{DEMAIN}T20:00")
        self.publier(self.zoe, type="entraide", titre="Une robe de soirée")
        for genre in ("publications", "evenements", "entraide"):
            trouves = self.ines.get(f"/api/recherche?q=soiree&genre={genre}").get_json()
            self.assertEqual({nom: len(liste) for nom, liste in trouves.items() if liste}, {genre: 1})

    def test_pages(self):
        anonyme = self.app.test_client()
        for adresse in ("/evenements", "/entraide", "/garde-robe", "/garde-robe/vitrine", "/recherche",
                        "/garde-robe/ajouter", "/garde-robe/demandes", "/publier?type=entraide",
                        "/publier?type=evenement"):
            self.assertEqual(self.zoe.get(adresse).status_code, 200, adresse)
            self.assertEqual(anonyme.get(adresse).status_code, 302, adresse)
        self.assertEqual(anonyme.get("/api/recherche?q=a").status_code, 401)
        self.assertEqual(self.zoe.get("/garde-robe/999").status_code, 404)

    def test_exemples_ajoutes_une_seule_fois(self):
        import seed
        with self.app.app_context():
            for nom, ecole, promo, email, description in seed.UTILISATRICES:
                utilisatrice.creer(nom, ecole, email, "x", promo, description)
            seed.ajouter_exemples()
            total = get_db().execute("SELECT COUNT(*) AS n FROM vetement").fetchone()["n"]
            seed.ajouter_exemples()
            self.assertEqual(get_db().execute("SELECT COUNT(*) AS n FROM vetement").fetchone()["n"], total)
            self.assertGreater(total, 10)


if __name__ == "__main__":
    unittest.main()
