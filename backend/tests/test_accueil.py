"""La page d'accueil, « Je viens seule » et la cloche."""
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import create_app
from db import get_db, init_db
from modeles import (
    amitie, commentaire, demande, entraide, evenement, moderation, post, utilisatrice, vetement,
)
from routes.residence import enumerer, tenues

EVENEMENT = {"titre": "Pique-nique", "lieu": "Parc", "date_evenement": "2099-06-01 12:30",
             "officiel": False, "organisateur": None, "avec_bouton": True}
ENTRAIDE = {"titre": "Une calculatrice", "lieu": "Champs", "date_besoin": None}


class TestAccueil(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.chemin = Path(dossier.name) / "a.db"
        self.app.config.update(DATABASE=str(self.chemin), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.moi, self.lea, self.ines, self.sarah = [
            utilisatrice.creer(f"{nom} Martin", "ENPC", f"{nom}@enpc.fr", "x")
            for nom in ("Moi", "Lea", "Ines", "Sarah")
        ]

    def client(self, qui=None):
        client = self.app.test_client()
        if qui is not None:
            with client.session_transaction() as session:
                session["utilisatrice_id"] = qui
        return client

    def cloche(self, qui=None):
        return self.client(qui or self.moi).get("/api/notifications").json

    def point(self, qui=None):
        return 'aria-label="Pour toi : on' in self.client(qui or self.moi).get("/fil").text

    def amies(self, une, autre):
        amitie.choisir(une, autre, "amie")
        amitie.choisir(autre, une, "amie")

    # ---------- La page ----------

    def test_il_faut_etre_connectee(self):
        for adresse in ("/", "/accueil", "/fil"):
            reponse = self.client().get(adresse)
            self.assertEqual(reponse.status_code, 302)
            self.assertIn("/connexion", reponse.location)
        for adresse in ("/api/notifications", "/api/accueil/nouvelles"):
            self.assertEqual(self.client().get(adresse).status_code, 401)

    def test_page_sans_aucune_donnee(self):
        get_db().execute("DELETE FROM utilisatrice WHERE id <> ?", (self.moi,))
        get_db().commit()
        page = self.client(self.moi).get("/accueil")
        self.assertEqual(page.status_code, 200)
        for phrase in ("Tu as déjà croisé tout le monde", "Rien de prévu", "Les cintres sont vides"):
            self.assertIn(phrase, page.text)
        self.assertEqual(self.client(self.moi).get("/api/accueil/nouvelles").json["posts"], [])
        self.assertEqual(self.cloche(), {"attend": [], "suite": []})

    def test_regarder_une_fenetre_ne_laisse_pas_de_trace(self):
        page = self.client(self.moi).get("/accueil").text
        self.assertIn("Trois filles ont laissé la lumière allumée", page)
        self.assertEqual(get_db().execute("SELECT COUNT(*) AS n FROM rencontre").fetchone()["n"], 0)
        self.assertEqual(self.cloche(self.lea)["attend"], [])

    def test_le_fil_a_sa_page(self):
        client = self.client(self.moi)
        self.assertIn('id="fil"', client.get("/fil").text)
        self.assertNotIn('id="fil"', client.get("/accueil").text)
        self.assertIn('href="/fil"', client.get("/entraide").text)

    def test_nouvelles(self):
        post.creer(self.moi, "Le mien")
        de_lea = post.creer(self.lea, "Celui de Léa")
        post.creer(self.ines, "Réservé", visibilite="amies")
        cache = post.creer(self.sarah, "Sans mon nom", anonyme=True)
        commentaire.creer(de_lea, self.ines, "Bravo")
        commentaire.creer(de_lea, self.sarah, "Super")
        commentaire.creer(cache, self.sarah, "Merci")
        self.amies(self.moi, self.lea)
        client = self.client(self.moi)
        reponse = client.get("/api/accueil/nouvelles")
        self.assertEqual([p["id"] for p in reponse.json["posts"]], [cache, de_lea])
        self.assertEqual(reponse.json["posts"][1]["derniere_reponse"]["contenu"], "Super")
        self.assertIsNone(reponse.json["posts"][0]["derniere_reponse"]["profil"])
        self.assertNotIn("Sarah", str(reponse.json["posts"][0]))
        amies = client.get("/api/accueil/nouvelles?amies=1").json["posts"]
        self.assertEqual([p["id"] for p in amies], [de_lea])

    def test_tenues_des_autres_et_disponibles(self):
        for qui, titre, choix in ((self.lea, "Robe libre", "toutes"), (self.moi, "Ma robe", "toutes"),
                                  (self.ines, "Robe réservée", "amies")):
            vetement.creer(qui, titre, "robe_gala", "M", "Champs", "pret", visibilite=choix)
        hiver, ete = datetime(2026, 12, 1), datetime(2026, 6, 1)
        with self.app.test_request_context():
            self.assertEqual([t["titre"] for t in tenues(self.moi, hiver)], ["Robe libre"])
            vetement.creer(self.lea, "Pull", "pull", "M", "Champs", "don")
            self.assertEqual([t["occasion"] for t in tenues(self.moi, hiver)], ["Le gala", "L'hiver"])
            self.assertEqual([t["occasion"] for t in tenues(self.moi, ete)], ["Le gala"])
            get_db().execute("UPDATE vetement SET disponible = 0")
            self.assertEqual(tenues(self.moi, hiver), [])

    def test_demande_a_aider(self):
        self.assertIsNone(entraide.trouver_a_aider(self.moi))
        post.creer(self.moi, "", entraide=ENTRAIDE)
        self.assertIsNone(entraide.trouver_a_aider(self.moi))
        premiere = post.creer(self.lea, "", entraide=ENTRAIDE)
        seconde = post.creer(self.ines, "", entraide=ENTRAIDE)
        self.assertEqual(entraide.trouver_a_aider(self.moi)["id"], seconde)
        entraide.aider(seconde, self.moi, "J'arrive")
        self.assertEqual(entraide.trouver_a_aider(self.moi)["id"], premiere)

    # ---------- « Je viens seule » ----------

    def test_les_filles_seules_se_voient_entre_elles_seulement(self):
        identifiant = post.creer(self.sarah, "", evenement=EVENEMENT)
        adresse = f"/api/evenements/{identifiant}/seule"
        reponse = self.client(self.moi).put(adresse).json["sortie"]
        self.assertTrue(reponse["seule"])
        self.assertIn("la première", reponse["phrase"])
        # Sarah organise et Léa participe, mais sans venir seules : elles ne l'apprennent pas.
        evenement.participer(identifiant, self.lea)
        for qui in (self.sarah, self.lea):
            self.assertEqual(evenement.lister_seules(identifiant, qui), [])
            carte = self.client(qui).get(f"/api/posts/{identifiant}")
            self.assertEqual((carte.json["evenement"]["seule"], carte.json["evenement"]["seules"]), (False, 0))
            self.assertNotIn("Moi", carte.text)
            # Elles voient que « Moi » vient, jamais qu'elle vient seule.
            menu = self.client(qui).get(f"/api/evenements/{identifiant}/participantes").json
            self.assertEqual(menu["seules"], [])
            moi = next(p for p in menu["autres"] if p["nom"] == "Moi Martin")
            self.assertEqual(set(moi), {"nom", "ecole", "initiales", "photo_profil", "profil"})
        # Inès vient seule aussi : chacune voit l'autre.
        self.assertIn("Moi vient seule aussi", self.client(self.ines).put(adresse).json["sortie"]["phrase"])
        self.assertEqual([p["id"] for p in evenement.lister_seules(identifiant, self.moi)], [self.ines])
        moderation.mettre_en_sourdine(self.ines, self.moi)
        self.assertEqual(evenement.lister_seules(identifiant, self.moi), [])
        self.assertFalse(self.client(self.moi).delete(adresse).json["sortie"]["seule"])
        self.assertEqual(evenement.compter(identifiant), 2)

    def test_je_viens_seule_sur_les_cartes(self):
        identifiant = post.creer(self.sarah, "", evenement=EVENEMENT)
        post.creer(self.sarah, "", evenement={**EVENEMENT, "titre": "Cinéma"})
        adresse, client = f"/api/evenements/{identifiant}", self.client(self.moi)

        def onglet(qui):
            return [p["evenement"]["titre"] for p in self.client(qui).get("/api/evenements?genre=seule").json["posts"]]
        evenement.venir_seule(identifiant, self.ines)
        # « J'y vais » ne dit rien des filles seules ; « Je viens seule » compte aussi comme une venue.
        sans_seule = {"participe": True, "participantes": 2, "seule": False, "seules": 0}
        self.assertEqual(client.put(f"{adresse}/participation").json, sans_seule)
        self.assertEqual(onglet(self.moi), [])
        etat = client.put(f"{adresse}/seule").json["evenement"]
        self.assertEqual((etat["participe"], etat["participantes"]), (True, 2))
        self.assertEqual((etat["seule"], etat["seules"]), (True, 1))
        self.assertEqual(client.get(f"/api/posts/{identifiant}").json["evenement"]["seules"], 1)
        self.assertEqual((onglet(self.moi), onglet(self.lea)), (["Pique-nique"], []))
        # Ne plus venir seule, c'est toujours venir.
        self.assertEqual(client.put(f"{adresse}/participation").json, sans_seule)
        self.assertEqual(client.delete(f"{adresse}/participation").json["participantes"], 1)

    def test_menu_des_participantes(self):
        identifiant = post.creer(self.sarah, "", evenement=EVENEMENT)
        client = self.client(self.moi)

        def menu():
            reponse = client.get(f"/api/evenements/{identifiant}/participantes").json
            return [[p["nom"].split()[0] for p in reponse[groupe]] for groupe in ("seules", "autres")]
        self.assertEqual(menu(), [[], []])
        for qui in (self.moi, self.ines, self.lea, self.sarah):
            evenement.participer(identifiant, qui)
        # Je ne suis pas dans ma propre liste, et mes amies passent devant.
        self.assertEqual(menu(), [[], ["Ines", "Lea", "Sarah"]])
        self.amies(self.moi, self.sarah)
        self.assertEqual(menu(), [[], ["Sarah", "Ines", "Lea"]])
        # Une fille seule n'est mise à part que si je viens seule aussi, et n'est citée qu'une fois.
        evenement.venir_seule(identifiant, self.ines)
        self.assertEqual(menu(), [[], ["Sarah", "Ines", "Lea"]])
        evenement.venir_seule(identifiant, self.moi)
        self.assertEqual(menu(), [["Ines"], ["Sarah", "Lea"]])
        # Une fille mise en sourdine disparaît, dans les deux sens.
        moderation.mettre_en_sourdine(self.lea, self.moi)
        moderation.mettre_en_sourdine(self.moi, self.ines)
        self.assertEqual(menu(), [[], ["Sarah"]])
        profil = client.get(f"/api/evenements/{identifiant}/participantes").json["autres"][0]["profil"]
        self.assertEqual(client.get(profil).status_code, 200)

    def test_menu_des_participantes_refuse(self):
        sans_bouton = post.creer(self.lea, "", evenement={**EVENEMENT, "avec_bouton": False})
        for identifiant, code in ((sans_bouton, 400), (999, 404)):
            reponse = self.client(self.moi).get(f"/api/evenements/{identifiant}/participantes")
            self.assertEqual(reponse.status_code, code)
        visiteuse = self.app.test_client().get(f"/api/evenements/{sans_bouton}/participantes")
        self.assertEqual(visiteuse.status_code, 401)

    def test_venir_seule_refuse(self):
        sans_bouton = post.creer(self.lea, "", evenement={**EVENEMENT, "avec_bouton": False})
        texte = post.creer(self.lea, "Bonjour")
        client = self.client(self.moi)
        for identifiant, code in ((sans_bouton, 400), (texte, 404), (999, 404)):
            self.assertEqual(client.put(f"/api/evenements/{identifiant}/seule").status_code, code)

    def test_ancienne_base_mise_a_jour(self):
        connexion = sqlite3.connect(self.chemin)
        connexion.executescript(
            "DROP TABLE participation; CREATE TABLE participation "
            "(post_id INTEGER NOT NULL, utilisatrice_id INTEGER NOT NULL, "
            "PRIMARY KEY (post_id, utilisatrice_id));"
        )
        connexion.close()
        identifiant = post.creer(self.lea, "", evenement=EVENEMENT)
        get_db().execute("INSERT INTO participation VALUES (?, ?)", (identifiant, self.moi))
        get_db().commit()
        init_db()
        self.assertFalse(evenement.vient_seule(identifiant, self.moi))
        evenement.venir_seule(identifiant, self.moi)
        self.assertTrue(evenement.vient_seule(identifiant, self.moi))

    # ---------- La cloche ----------

    def test_enumerer(self):
        self.assertEqual(enumerer([]), "")
        self.assertEqual(enumerer(["Lucie"]), "Lucie")
        self.assertEqual(enumerer(["Lucie", "Elena"]), "Lucie et Elena")
        self.assertEqual(enumerer(["Lucie", "Elena", "Mei"]), "Lucie, Elena et Mei")
        self.assertEqual(enumerer("ABCDEFGH"), "A, B et 6 autres")

    def test_demandes_d_amitie_regroupees(self):
        self.assertFalse(self.point())
        for qui in (self.lea, self.ines):
            amitie.choisir(qui, self.moi, "amie")
        amitie.choisir(self.sarah, self.moi, "passer")
        lignes = self.cloche()["attend"]
        self.assertEqual(len(lignes), 1)
        self.assertEqual({"Lea", "Ines"}, set(lignes[0]["qui"].split(" et ")))
        self.assertTrue(lignes[0]["nouveau"])
        self.assertNotIn("Sarah", str(lignes))
        self.assertTrue(self.point())
        self.client(self.moi).get("/rencontres/amies")
        self.assertFalse(self.point())
        self.assertFalse(self.cloche()["attend"][0]["nouveau"])

    def test_aide_et_vetement(self):
        identifiant = post.creer(self.moi, "", entraide=ENTRAIDE)
        entraide.aider(identifiant, self.lea, "J'en ai une")
        self.assertIn("Une calculatrice", str(self.cloche()["attend"]))
        self.assertTrue(self.point())
        vetement.creer(self.lea, "Robe", "robe", "M", "Champs", "pret")
        demande.emprunter(1, self.ines, "2099-01-01", None)
        ligne = self.cloche(self.lea)["attend"][0]
        self.assertEqual((ligne["qui"], ligne["detail"]), ("Ines", "Robe"))
        self.assertTrue(self.point(self.lea))

    def test_un_refus_n_allume_pas_la_cloche(self):
        vetement.creer(self.lea, "Robe", "robe", "M", "Champs", "pret")
        demande.emprunter(1, self.moi, "2099-01-01", None)
        demande.refuser(1)
        cloche = self.cloche()
        self.assertEqual(cloche["attend"], [])
        self.assertEqual([groupe["titre"] for groupe in cloche["suite"]], ["Garde-robe"])
        self.assertFalse(self.point())

    def test_la_cloche_ne_compte_que_les_reponses_pour_moi(self):
        identifiant = post.creer(self.moi, "Mon texte")

        def dire(qui, contenu, cible=None):
            return commentaire.trouver_par_id(commentaire.creer(identifiant, qui, contenu, cible))

        de_lea = dire(self.lea, "Bravo")
        de_sarah = dire(self.sarah, "Pareil", de_lea)
        self.assertEqual(self.cloche()["suite"][0]["lignes"][0]["qui"], "Lea")
        de_moi = dire(self.moi, "Merci", de_sarah)
        dire(self.ines, "Avec plaisir", de_moi)
        self.assertEqual(self.cloche()["suite"][0]["lignes"][0]["qui"], "Ines et Lea")

    def test_reponses_a_mes_commentaires(self):
        def dire(publication, qui, contenu, cible=None):
            return commentaire.trouver_par_id(commentaire.creer(publication, qui, contenu, cible))

        def recues():
            groupes = {groupe["titre"]: groupe["lignes"] for groupe in self.cloche()["suite"]}
            self.assertNotIn("Tes publications", groupes)
            return [(l["qui"], l["detail"], l["adresse"]) for l in groupes.get("Tes commentaires", [])]

        chez_lea = post.creer(self.lea, "Mon stage")
        mien = dire(chez_lea, self.moi, "Bravo")
        dire(chez_lea, self.ines, "Un commentaire pour Léa")
        self.assertEqual(recues(), [])
        de_sarah = dire(chez_lea, self.sarah, "Pareil", mien)
        dire(chez_lea, self.ines, "Je réponds à Sarah", de_sarah)
        detail = "Sous «\N{NO-BREAK SPACE}Mon stage\N{NO-BREAK SPACE}»"
        adresse = f"/publication/{chez_lea}#commentaire-"
        self.assertEqual(recues(), [("Sarah", detail, f"{adresse}{de_sarah['id']}")])
        # Moi citée avec le « @ », dans le fil d'une autre.
        encore = dire(chez_lea, self.moi, "Merci", de_sarah)
        derniere = dire(chez_lea, self.lea, "Avec plaisir", encore)
        self.assertEqual(recues(), [("Lea et Sarah", detail, f"{adresse}{derniere['id']}")])
        moderation.mettre_en_sourdine(self.moi, self.sarah)
        self.assertEqual([qui for qui, *_ in recues()], ["Lea"])
        self.assertFalse(self.point())
        # Une publication devenue réservée aux amies ne se devine pas depuis la cloche.
        get_db().execute("UPDATE post SET visibilite = 'amies' WHERE id = ?", (chez_lea,))
        get_db().commit()
        self.assertEqual(recues(), [])

    def test_la_cloche_garde_l_autrice_anonyme(self):
        secret = post.creer(self.sarah, "Un secret", anonyme=True)
        mien = commentaire.trouver_par_id(commentaire.creer(secret, self.moi, "Courage"))
        commentaire.creer(secret, self.sarah, "Merci", mien)
        for _ in range(2):
            cloche = self.cloche()
            (ligne,) = cloche["suite"][0]["lignes"]
            self.assertEqual((ligne["qui"], ligne["phrase"]), ("L'autrice", "t'a répondu"))
            self.assertEqual(ligne["visages"], [{"initiales": "?", "photo_profil": None}])
            self.assertNotIn("Sarah", str(cloche))
            moderation.mettre_en_sourdine(self.moi, self.sarah)  # et ça ne change rien

    def test_mes_publications(self):
        identifiant = post.creer(self.moi, "Mon texte")
        for qui in (self.moi, self.lea, self.ines):
            self.client(qui).put(f"/api/posts/{identifiant}/aime")
        commentaire.creer(identifiant, self.moi, "Moi-même")
        commentaire.creer(identifiant, self.sarah, "Bien vu")
        commentaire.creer(identifiant, self.sarah, "Vraiment")
        cloche = self.cloche()
        self.assertEqual(cloche["attend"], [])
        reponse, aimes = cloche["suite"][0]["lignes"]
        self.assertEqual((reponse["qui"], reponse["phrase"]), ("Sarah", "t'a répondu"))
        self.assertEqual((aimes["qui"], aimes["detail"], aimes["visages"]), ("2 filles", "«\N{NO-BREAK SPACE}Mon texte\N{NO-BREAK SPACE}»", []))
        self.assertFalse(self.point())


if __name__ == "__main__":
    unittest.main()
