import io
import os
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import amitie, interet, moderation, photo_profil, rencontre, utilisatrice


class TestRencontres(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "r.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.moi, self.ines, self.lea, self.sarah = [
            utilisatrice.creer(nom, "ENPC", f"{nom}@enpc.fr", "x")
            for nom in ("Moi", "Inès", "Léa", "Sarah")
        ]

    def repondre(self, qui, categorie, *choix, importance=None):
        interet.repondre(qui, categorie, choix, [], importance)

    def ordre(self, qui=None):
        return [p["compte"]["id"] for p in rencontre.proposer(qui or self.moi)]

    def test_points(self):
        self.assertEqual(rencontre.calculer_points(8, 8, None, None), 1)
        self.assertEqual(rencontre.calculer_points(8, 2, None, None), 3)
        self.assertEqual(rencontre.calculer_points(8, 2, 10, 10), 6)

    def test_plus_de_gouts_communs_passe_devant(self):
        self.repondre(self.moi, "sport", "Escalade", "Yoga")
        self.repondre(self.lea, "sport", "Yoga")
        self.repondre(self.ines, "sport", "Escalade", "Yoga")
        self.repondre(self.sarah, "sport", "Judo")
        self.assertEqual(self.ordre(), [self.ines, self.lea, self.sarah])
        self.assertEqual(rencontre.proposer(self.moi)[0]["communs"], ["Escalade", "Yoga"])

    def test_gout_rare_passe_devant(self):
        self.repondre(self.moi, "sport", "Yoga", "Escalade")
        self.repondre(self.ines, "sport", "Yoga")
        self.repondre(self.sarah, "sport", "Yoga")
        self.repondre(self.lea, "sport", "Escalade")
        self.assertEqual(self.ordre()[0], self.lea)

    def test_importance_passe_devant(self):
        self.repondre(self.moi, "sport", "Yoga")
        self.repondre(self.moi, "musique", "Jazz")
        self.repondre(self.ines, "sport", "Yoga", importance=2)
        self.repondre(self.lea, "musique", "Jazz", importance=9)
        self.assertEqual(self.ordre(), [self.lea, self.ines, self.sarah])

    def test_mentorat_est_complementaire(self):
        self.repondre(self.moi, "recherche", "Trouver une mentor")
        self.repondre(self.ines, "recherche", "Trouver une mentor")
        self.repondre(self.lea, "recherche", "Être mentor")
        self.assertEqual(self.ordre(), [self.lea, self.ines, self.sarah])
        self.assertEqual(rencontre.proposer(self.moi)[1]["communs"], [])
        self.assertEqual(rencontre.proposer(self.moi)[0]["communs"], ["Peut être ta mentor"])
        self.assertEqual(rencontre.proposer(self.lea)[0]["communs"], ["Cherche une mentor"])

    def test_sourdine_dans_les_deux_sens_et_comptes_officiels(self):
        for qui in (self.moi, self.ines, self.lea, self.sarah):
            self.repondre(qui, "sport", "Yoga")
        moderation.mettre_en_sourdine(self.moi, self.ines)
        get_db().execute("UPDATE utilisatrice SET officielle = 1 WHERE id = ?", (self.sarah,))
        get_db().commit()
        self.assertEqual(self.ordre(), [self.lea])
        self.assertNotIn(self.moi, self.ordre(self.ines))

    def client(self, qui):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["utilisatrice_id"] = qui
        return client

    def choisir(self, qui, cible, choix):
        return self.client(qui).put(f"/api/rencontres/{cible}", json={"choix": choix})

    def test_premiere_visite_propose_les_photos_puis_les_questions(self):
        client = self.client(self.moi)
        self.assertEqual(client.get("/rencontres").location, "/rencontres/photos")
        self.assertIn("Montre qui tu es", client.get("/rencontres/photos").text)
        # Depuis le profil, « OK » y ramène, même avant la première visite de Rencontres.
        self.assertIn("/rencontres/photos?depuis=profil", client.get("/profil").text)
        page = client.get("/rencontres/photos?depuis=profil").text
        self.assertIn('href="/profil">OK</a>', page)
        self.assertNotIn("/rencontres/photos/suite", page)
        self.assertEqual(client.post("/rencontres/photos/suite").location, "/rencontres")
        self.assertEqual(client.get("/rencontres").location, "/interets")
        interet.tout_passer(self.moi)
        self.assertIn('id="donnees-pile"', client.get("/rencontres").text)

    def test_un_profil_choisi_ou_passe_ne_revient_pas(self):
        self.choisir(self.moi, self.ines, "amie")
        self.choisir(self.moi, self.lea, "passer")
        self.assertEqual(self.ordre(), [self.sarah])
        self.client(self.moi).delete(f"/api/rencontres/{self.ines}")
        self.assertEqual(self.ordre(), [self.ines, self.sarah])
        pile = self.client(self.moi).post("/api/rencontres/revoir").get_json()
        self.assertEqual([p["id"] for p in pile["profils"]], [self.ines, self.lea, self.sarah])
        self.assertEqual(pile["passees"], 0)

    def test_deux_demandes_font_deux_amies(self):
        self.assertFalse(self.choisir(self.ines, self.moi, "amie").get_json()["amies"])
        self.assertEqual(self.ordre()[0], self.ines)
        self.assertEqual(amitie.compter_nouvelles(self.moi), 1)
        reponse = self.choisir(self.moi, self.ines, "amie").get_json()
        self.assertTrue(reponse["amies"])
        self.assertEqual(reponse["amie"]["contacts"][0]["valeur"], "Inès@enpc.fr")
        self.assertEqual(amitie.compter_nouvelles(self.moi), 0)
        self.assertEqual(amitie.compter_nouvelles(self.ines), 1)
        for une, autre in ((self.moi, self.ines), (self.ines, self.moi)):
            self.assertEqual([a["id"] for a in amitie.lister_amies(une)], [autre])
            self.assertEqual(amitie.demandes_recues(une), [])
        self.client(self.ines).get("/rencontres/amies")
        self.assertEqual(amitie.compter_nouvelles(self.ines), 0)

    def test_passer_reste_secret(self):
        """Pour Moi, rien ne change selon qu'Inès a passé son profil ou n'est jamais venue."""
        def ce_que_je_vois():
            client = self.client(self.moi)
            return [client.get(page).text for page in
                    ("/api/rencontres", "/rencontres/amies", f"/profil/{self.ines}?depuis=rencontres")]
        avant = ce_que_je_vois()
        self.choisir(self.ines, self.moi, "passer")
        self.assertEqual(ce_que_je_vois(), avant)
        self.assertEqual(self.choisir(self.moi, self.ines, "amie").get_json(),
                         self.choisir(self.moi, self.lea, "amie").get_json())

    def test_passer_n_efface_pas_une_demande(self):
        self.choisir(self.moi, self.ines, "amie")
        self.choisir(self.moi, self.ines, "passer")
        self.assertTrue(amitie.a_demande(self.moi, self.ines))

    def test_choix_refuses(self):
        self.assertEqual(self.choisir(self.moi, self.moi, "amie").status_code, 404)
        self.assertEqual(self.choisir(self.moi, 999, "amie").status_code, 404)
        self.assertEqual(self.choisir(self.moi, self.ines, "detester").status_code, 400)
        self.assertEqual(self.client(self.moi).put(f"/api/rencontres/{self.ines}", json=[]).status_code, 400)
        self.assertEqual(self.app.test_client().get("/api/rencontres").status_code, 401)

    def test_photos_qui_decrivent(self):
        client = self.client(self.ines)
        jpeg = b"\xff\xd8\xff\xe0" + b"0" * 50

        def envoyer(type_photo, *legendes, octets=jpeg):
            return client.post("/api/photos-profil", data={
                "type": type_photo, "legende": list(legendes),
                "photo": [(io.BytesIO(octets), "p.jpg") for _ in legendes],
            })
        self.assertEqual(envoyer("passion", "", octets=b"pas une image").status_code, 400)
        self.assertEqual(envoyer("passion").status_code, 400)
        self.assertEqual(envoyer("nimporte", "").status_code, 400)
        photo = envoyer("projet", "  En   mer ").get_json()["ids"][0]
        # Cinq photos par type : une de trop et rien n'est ajouté, mais les autres types restent libres.
        self.assertEqual(envoyer("projet", *"abcde").status_code, 400)
        self.assertEqual(len(envoyer("projet", "Le pont", "", "", "").get_json()["ids"]), 4)
        self.assertEqual(envoyer("projet", "").status_code, 400)
        self.assertEqual(envoyer("animal", "Mousse").status_code, 201)
        # Une photo d'avant les types : gardée, rangée à la fin.
        photo_profil.ajouter(self.ines, None, [("ancienne.jpg", "Avant")])
        page = client.get("/rencontres/photos").text
        self.assertIn("5 sur 5", page)
        self.assertNotIn('data-type="projet"', page)
        self.assertIn('data-type="animal" data-titre="Ton animal" data-places="4"', page)
        self.assertIn("Autres photos", page)
        profils = self.client(self.moi).get("/api/rencontres").get_json()["profils"]
        carte = next(p for p in profils if p["id"] == self.ines)
        self.assertEqual([p["legende"] for p in carte["photos"]],
                         ["Mousse", "En mer", "Le pont", None, None, None, "Avant"])
        profil = self.client(self.moi).get(f"/profil/{self.ines}").text
        self.assertLess(profil.index("<h2>Animal</h2>"), profil.index("<h2>Projet</h2>"))
        self.assertIn("En mer", profil)
        self.assertEqual(self.client(self.moi).delete(f"/api/photos-profil/{photo}").status_code, 404)
        self.assertEqual(client.delete(f"/api/photos-profil/{photo}").status_code, 200)

    def test_boutons_de_choix_seulement_depuis_rencontres(self):
        client = self.client(self.moi)
        self.assertIn('id="choix-profil"', client.get(f"/profil/{self.ines}?depuis=rencontres").text)
        self.assertNotIn('id="choix-profil"', client.get(f"/profil/{self.ines}").text)


if __name__ == "__main__":
    unittest.main()
