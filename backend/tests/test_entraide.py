"""L'entraide sans messagerie : chacune donne un contact, au bon moment et à la bonne personne."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import contact, entraide, post, utilisatrice

INSTA = {"type": "instagram", "valeur": "@ines.beta"}
TELEPHONE = {"type": "telephone", "valeur": "06 39 98 00 01"}


class TestEntraide(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "e.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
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

    def demander(self, client=None, **champs):
        """Une demande de Zoé. Renvoie son numéro et l'adresse de ses aides."""
        reponse = (client or self.zoe).post(
            "/api/posts", data={"type": "entraide", "titre": "Raclette", **champs}
        )
        self.assertEqual(reponse.status_code, 201, reponse.text)
        identifiant = reponse.get_json()["id"]
        return identifiant, f"/api/entraide/{identifiant}/aides"

    def aider(self, client, adresse, moyen=INSTA, message="J'en ai un"):
        reponse = client.post(adresse, json={"message": message, "contact": moyen})
        self.assertEqual(reponse.status_code, 201, reponse.text)
        return reponse.get_json()["contact"]

    def numero_aide(self, adresse, rang=0):
        return entraide.lister_aides(int(adresse.split("/")[3]))[rang]["id"]

    def page(self, client, onglet="recues"):
        return client.get(f"/entraide/coups-de-main?onglet={onglet}").text

    def cloche(self, client):
        reponse = client.get("/api/notifications").get_json()
        return (
            [f"{ligne['qui']} {ligne['phrase']} | {ligne['detail']}" for ligne in reponse["attend"]],
            [f"{ligne['qui']} {ligne['phrase']} | {ligne['detail']}"
             for groupe in reponse["suite"] if groupe["titre"] == "Entraide" for ligne in groupe["lignes"]],
        )

    # ---------- Le parcours ----------

    def test_du_je_peux_aider_au_c_est_regle(self):
        identifiant, adresse = self.demander()
        self.assertIsNone(self.aider(self.ines, adresse))
        self.assertIn("Inès propose de t'aider | Raclette", self.cloche(self.zoe)[0])
        self.assertIn('class="pastille"', self.zoe.get("/fil").text)
        page = self.page(self.zoe)
        for attendu in ("J&#39;en ai un", "ines.beta", "Oui, merci !", "Nouveau"):
            self.assertIn(attendu, page)
        self.assertNotIn('class="pastille"', self.zoe.get("/fil").text)
        self.assertIn("En attente", self.page(self.ines, "donnees"))

        oui = f"{adresse}/{self.numero_aide(adresse)}/accepter"
        self.assertEqual(self.zoe.post(oui, json={}).status_code, 400)
        self.assertEqual(self.zoe.post(oui, json={"contact": TELEPHONE}).status_code, 200)
        self.assertEqual(self.zoe.post(oui, json={"contact": TELEPHONE}).status_code, 409)
        self.assertEqual(self.cloche(self.ines), (["Zoé dit oui à ton aide | Raclette"], []))
        self.assertIn("Pour toi : on", self.ines.get("/fil").text)
        moyen = self.ines.get(f"/api/posts/{identifiant}").get_json()["entraide"]["contact"]["moyen"]
        self.assertEqual((moyen["valeur"], moyen["numero"]), ("06 39 98 00 01", "0639980001"))
        page = self.page(self.ines, "donnees")
        for attendu in ("Elle a dit oui !", "06 39 98 00 01", 'href="sms:0639980001"'):
            self.assertIn(attendu, page)
        self.assertEqual(self.cloche(self.ines), ([], []))
        self.assertIn("Tu lui as dit oui", self.page(self.zoe))

        self.zoe.put(f"/api/entraide/{identifiant}/resolue")
        self.assertEqual(self.cloche(self.ines), ([], ["Zoé n'a plus besoin d'aide, merci à toi | Raclette"]))
        self.assertNotIn("Pour toi : on", self.ines.get("/fil").text)
        # De quoi se rendre la raclette : les contacts échangés restent.
        self.assertIn("06 39 98 00 01", self.page(self.ines, "donnees"))
        self.assertIn("ines.beta", self.page(self.zoe))
        self.assertEqual(self.lea.post(adresse, json={"message": "moi", "contact": INSTA}).status_code, 409)

    def test_c_est_regle_previent_les_autres_et_efface_leur_contact(self):
        identifiant, adresse = self.demander()
        self.aider(self.ines, adresse)
        self.aider(self.lea, adresse, TELEPHONE)
        self.assertEqual(self.lea.put(f"/api/entraide/{identifiant}/resolue").status_code, 404)
        self.zoe.post(f"{adresse}/{self.numero_aide(adresse)}/accepter", json={"contact": INSTA})
        self.zoe.put(f"/api/entraide/{identifiant}/resolue")
        self.assertEqual(self.cloche(self.lea)[1], ["Zoé n'a plus besoin d'aide, merci à toi | Raclette"])
        self.assertNotIn("06 39 98 00 01", self.page(self.zoe))
        self.assertIn("Merci d'avoir proposé", self.page(self.lea, "donnees"))
        self.assertIsNone(entraide.lister_aides(identifiant)[1]["contact_valeur"])
        tard = f"{adresse}/{self.numero_aide(adresse, 1)}/accepter"
        self.assertEqual(self.zoe.post(tard, json={"contact": INSTA}).status_code, 409)
        # Un deuxième clic ne redonne pas la nouvelle.
        self.zoe.put(f"/api/entraide/{identifiant}/resolue")
        self.assertEqual(self.cloche(self.lea)[1], [])

    def test_retirer_sa_proposition(self):
        _, adresse = self.demander()
        self.aider(self.ines, adresse)
        self.assertEqual(self.ines.delete(adresse).status_code, 200)
        self.assertNotIn("ines.beta", self.page(self.zoe))
        self.aider(self.ines, adresse)
        self.zoe.post(f"{adresse}/{self.numero_aide(adresse)}/accepter", json={"contact": INSTA})
        self.assertEqual(self.ines.delete(adresse).status_code, 409)

    def test_la_page_s_ouvre_du_cote_de_la_nouvelle(self):
        _, adresse = self.demander()
        self.aider(self.ines, adresse)
        self.zoe.post(f"{adresse}/{self.numero_aide(adresse)}/accepter", json={"contact": INSTA})
        self.assertIn('id="recues" role="tabpanel" hidden', self.ines.get("/entraide/coups-de-main").text)
        self.assertIn('id="donnees" role="tabpanel" hidden', self.ines.get("/entraide/coups-de-main").text)
        self.assertEqual(self.app.test_client().get("/entraide/coups-de-main").status_code, 302)

    # ---------- À qui se montrent les contacts et les noms ----------

    def test_un_contact_ne_se_montre_qu_a_la_bonne_personne(self):
        contact.ajouter(self.ids[1], "telephone", "06 39 98 00 01")  # réservé aux amies
        identifiant, adresse = self.demander()
        self.aider(self.ines, adresse, TELEPHONE)
        self.assertIn("06 39 98 00 01", self.page(self.zoe))
        self.assertNotIn("06 39 98 00 01", self.zoe.get(f"/profil/{self.ids[1]}").text)
        self.zoe.post(f"{adresse}/{self.numero_aide(adresse)}/accepter",
                      json={"contact": {"type": "email", "valeur": "secret@enpc.fr"}})
        vu_par_lea = [
            self.lea.get(f"/api/posts/{identifiant}").text, self.lea.get("/api/posts?type=entraide").text,
            self.lea.get("/entraide/coups-de-main").text, self.lea.get("/entraide").text,
        ]
        for texte in vu_par_lea:
            self.assertNotIn("06 39 98 00 01", texte)
            self.assertNotIn("secret@enpc.fr", texte)
        self.assertIsNone(self.lea.get(f"/api/posts/{identifiant}").get_json()["entraide"]["aides"])
        numero = self.numero_aide(adresse)
        self.assertEqual(self.lea.post(f"{adresse}/{numero}/accepter", json={"contact": INSTA}).status_code, 404)

    def test_on_n_accepte_pas_l_aide_d_une_autre_demande(self):
        _, chez_zoe = self.demander()
        ailleurs, _ = self.demander(self.lea)
        self.aider(self.ines, chez_zoe)
        numero = self.numero_aide(chez_zoe)
        reponse = self.lea.post(f"/api/entraide/{ailleurs}/aides/{numero}/accepter", json={"contact": INSTA})
        self.assertEqual(reponse.status_code, 409)
        self.assertFalse(entraide.lister_aides(int(chez_zoe.split("/")[3]))[0]["acceptee"])

    def test_demande_anonyme_devoilee_au_oui_seulement(self):
        identifiant, adresse = self.demander(titre="Un conseil", anonyme="1")
        self.assertIsNone(self.aider(self.ines, adresse))
        self.aider(self.lea, adresse)

        def vu_par(client):
            return client.get(f"/api/posts/{identifiant}").text + self.page(client, "donnees")

        self.assertNotIn("Alpha", vu_par(self.ines))
        self.assertNotIn(f"/profil/{self.ids[0]}", vu_par(self.ines))
        self.assertIn("data-anonyme", self.page(self.zoe))
        self.zoe.post(f"{adresse}/{self.numero_aide(adresse)}/accepter", json={"contact": TELEPHONE})
        self.assertEqual(self.cloche(self.ines)[0], ["Zoé dit oui à ton aide | Un conseil"])
        self.assertIn("Alpha", vu_par(self.ines))
        self.zoe.put(f"/api/entraide/{identifiant}/resolue")
        self.assertEqual(self.cloche(self.lea)[1], ["L'autrice n'a plus besoin d'aide, merci à toi | Un conseil"])
        self.assertNotIn("Alpha", vu_par(self.lea))

    # ---------- La roue ----------

    def test_urgence(self):
        demande = {"besoin": "protection", "campus": "ENPC", "contact": TELEPHONE}
        for faux in ({"besoin": "x"}, {"campus": ""}, {"contact": None}, {"contact": {"type": [], "valeur": "a"}}):
            self.assertEqual(self.zoe.post("/api/entraide/urgences", json={**demande, **faux}).status_code, 400)
        cree = self.zoe.post("/api/entraide/urgences", json=demande)
        self.assertEqual(cree.status_code, 201)
        adresse = f"/api/entraide/{cree.get_json()['id']}/aides"
        vues = self.ines.get("/api/entraide/urgences")
        self.assertEqual(len(vues.get_json()["posts"]), 1)
        for secret in ("Alpha", "0639980001", "06 39 98 00 01"):
            self.assertNotIn(secret, vues.text)
        self.assertEqual(self.ines.get("/api/posts").get_json()["posts"], [])

        obtenu = self.aider(self.ines, adresse, message="")
        self.assertEqual((obtenu["auteur"], obtenu["moyen"]["numero"]), ("Zoé Alpha", "0639980001"))
        self.assertIn("Alpha", self.ines.get("/api/entraide/urgences").text)
        self.assertNotIn("Alpha", self.lea.get("/api/entraide/urgences").text)
        self.assertEqual(self.cloche(self.ines), ([], []))
        page = self.page(self.zoe)
        for attendu in ("Je peux t&#39;aider !", "ines.beta", "Vous êtes en contact"):
            self.assertIn(attendu, page)
        self.assertNotIn("data-accepter", page)

        get_db().execute("UPDATE post SET date_creation = datetime('now', '-25 hours')")
        get_db().commit()
        self.assertEqual(self.ines.get("/api/entraide/urgences").get_json()["posts"], [])
        self.assertEqual(self.lea.post(adresse, json={"contact": INSTA}).status_code, 409)
        self.assertIn("ines.beta", self.page(self.zoe))

    # ---------- Le contact choisi ----------

    def test_les_contacts_proposes(self):
        def proposes():
            return [(c["type"], c["valeur"]) for c in self.zoe.get("/api/contacts").get_json()["contacts"]]

        self.assertEqual(proposes(), [("email", "0@enpc.fr")])
        self.zoe.post("/profil/modifier", data={"telephone": "06 39 98 00 01"})
        self.assertEqual(proposes(), [("telephone", "0639980001")])
        self.zoe.post("/api/contacts", json=INSTA)
        self.assertEqual(proposes(), [("instagram", "ines.beta"), ("telephone", "0639980001")])
        self.zoe.post("/api/contacts", json=TELEPHONE)
        self.assertEqual(len(proposes()), 2)

    def test_un_contact_donne_est_verifie(self):
        _, adresse = self.demander()
        for faux in ({"type": "telephone", "valeur": "javascript:1"}, {"type": "email", "valeur": "non"},
                     {"type": "x", "valeur": "a"}, {"type": "instagram", "valeur": "  "}, "06", None):
            reponse = self.ines.post(adresse, json={"message": "moi", "contact": faux})
            self.assertEqual(reponse.status_code, 400, faux)
        self.assertEqual(self.ines.post(adresse, json={"contact": INSTA}).status_code, 400)
        self.assertEqual(self.zoe.post(adresse, json={"message": "moi", "contact": INSTA}).status_code, 400)
        # Un contact donné à la volée ne s'ajoute pas au profil.
        self.aider(self.ines, adresse)
        self.assertEqual(contact.lister(self.ids[1]), [])

    # ---------- Les réponses d'avant ----------

    def test_une_base_d_avant_garde_ses_reponses(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = str(Path(dossier) / "ancienne.db")
            schema = (Path(__file__).parent.parent / "schema.sql").read_text(encoding="utf-8")
            nouvelles = ("contact_type", "contact_valeur", "acceptee", "reponse_type", "reponse_valeur", "vue_aidante")
            ancien = "\n".join(l for l in schema.splitlines() if not l.strip().startswith(nouvelles))
            with sqlite3.connect(chemin) as base:
                base.executescript(ancien)
                base.executescript(
                    "INSERT INTO utilisatrice (id, nom, ecole, email, mot_de_passe_hache) VALUES "
                    "(1, 'Zoé Alpha', 'ENPC', 'z', 'x'), (2, 'Inès Beta', 'ENPC', 'i', 'x');"
                    "INSERT INTO post (id, auteur_id, contenu, type) VALUES (1, 1, '', 'entraide'), (2, 1, '', 'entraide');"
                    "INSERT INTO entraide (post_id, titre, besoin) VALUES (1, 'Raclette', NULL), (2, 'Chargeur', 'chargeur');"
                    "INSERT INTO aide (post_id, aidante_id, message) VALUES (1, 2, 'Moi'), (2, 2, 'Aussi');"
                )
            base.close()
            app = create_app()
            app.config.update(DATABASE=chemin, UPLOADS=dossier)
            with app.app_context():
                init_db()
                self.assertEqual([entraide.lister_aides(i)[0]["acceptee"] for i in (1, 2)], [0, 1])
                client = app.test_client()
                with client.session_transaction() as session:
                    session["utilisatrice_id"] = 1
                self.assertIn("Pas de contact laissé", client.get("/entraide/coups-de-main").text)


if __name__ == "__main__":
    unittest.main()
