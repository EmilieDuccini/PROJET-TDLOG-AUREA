"""Codes par mail : à l'inscription, et quand on a oublié son mot de passe."""
import os
import re
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

os.environ["DATABASE"] = str(Path(tempfile.mkdtemp()) / "test.db")

from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from db import init_db
from modeles import utilisatrice, verification

ZOE = {"nom": "Zoé Petit", "ecole": "ENPC", "email": "zoe@enpc.fr", "mot_de_passe": "motdepasse"}


class TestVerification(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.app = create_app()
        self.app.config.update(DATABASE=str(Path(dossier.name) / "v.db"), UPLOADS=dossier.name)
        contexte = self.app.app_context()
        contexte.push()
        self.addCleanup(contexte.pop)
        init_db()
        self.mails = []
        faux_envoi = patch("routes.auth.envoyer", side_effect=self.recevoir)
        faux_envoi.start()
        self.addCleanup(faux_envoi.stop)
        self.client = self.app.test_client()

    def recevoir(self, destinataire, sujet, texte):
        self.mails.append((destinataire, re.search(r"\b\d{6}\b", texte).group()))
        return True

    def mauvais(self):
        return "000000" if self.mails[-1][1] != "000000" else "111111"

    def attendre(self, minutes):
        plus_tard = verification.maintenant() + timedelta(minutes=minutes)
        horloge = patch("modeles.verification.maintenant", return_value=plus_tard)
        horloge.start()
        self.addCleanup(horloge.stop)

    def test_le_compte_n_existe_qu_apres_le_bon_code(self):
        reponse = self.client.post("/inscription", data=ZOE)
        self.assertEqual(reponse.location, "/verification")
        self.assertEqual(self.mails[0][0], "zoe@enpc.fr")
        self.assertIsNone(utilisatrice.trouver_par_email("zoe@enpc.fr"))
        self.assertEqual(self.client.post("/verification", data={"code": self.mauvais()}).status_code, 400)
        self.assertIsNone(utilisatrice.trouver_par_email("zoe@enpc.fr"))
        reponse = self.client.post("/verification", data={"code": self.mails[0][1]})
        self.assertEqual(reponse.location, "/accueil")
        self.assertEqual(utilisatrice.trouver_par_email("zoe@enpc.fr")["nom"], "Zoé Petit")

    def test_bloque_apres_cinq_erreurs(self):
        self.client.post("/inscription", data=ZOE)
        for _ in range(5):
            self.client.post("/verification", data={"code": self.mauvais()})
        self.assertEqual(self.client.post("/verification", data={"code": self.mails[0][1]}).status_code, 400)
        self.client.post("/verification/renvoyer")
        self.assertEqual(len(self.mails), 1)

    def test_le_code_expire(self):
        self.client.post("/inscription", data=ZOE)
        self.attendre(11)
        self.assertEqual(self.client.post("/verification", data={"code": self.mails[0][1]}).status_code, 400)

    def test_renvoyer_remplace_le_code_et_garde_l_inscription(self):
        self.client.post("/inscription", data=ZOE)
        self.client.post("/verification/renvoyer")
        self.assertEqual(len(self.mails), 1)
        self.attendre(2)
        self.client.post("/verification/renvoyer")
        self.assertEqual(len(self.mails), 2)
        self.client.post("/verification", data={"code": self.mails[1][1]})
        self.assertEqual(utilisatrice.trouver_par_email("zoe@enpc.fr")["nom"], "Zoé Petit")

    def test_mot_de_passe_oublie(self):
        utilisatrice.creer("Zoé", "ENPC", "zoe@enpc.fr", generate_password_hash("ancien-mdp"))
        self.client.post("/mot-de-passe-oublie", data={"email": "zoe@enpc.fr"})
        code = self.mails[0][1]
        self.client.post("/verification", data={"code": code, "mot_de_passe": "court"})
        reponse = self.client.post("/verification", data={"code": code, "mot_de_passe": "nouveau-mdp"})
        self.assertEqual(reponse.location, "/accueil")
        hache = utilisatrice.trouver_par_email("zoe@enpc.fr")["mot_de_passe_hache"]
        self.assertTrue(check_password_hash(hache, "nouveau-mdp"))

    def test_oubli_ne_dit_pas_si_le_compte_existe(self):
        reponse = self.client.post("/mot-de-passe-oublie", data={"email": "inconnue@enpc.fr"})
        self.assertEqual(reponse.location, "/verification")
        self.assertEqual(self.mails, [])
        reponse = self.client.post("/verification", data={"code": "123456", "mot_de_passe": "motdepasse"})
        self.assertEqual(reponse.status_code, 400)

    def test_un_code_d_inscription_ne_change_pas_un_mot_de_passe(self):
        self.client.post("/inscription", data=ZOE)
        with self.client.session_transaction() as session:
            session["verification"] = {"email": "zoe@enpc.fr", "usage": "mot_de_passe"}
        reponse = self.client.post(
            "/verification", data={"code": self.mails[0][1], "mot_de_passe": "motdepasse"}
        )
        self.assertEqual(reponse.status_code, 400)


if __name__ == "__main__":
    unittest.main()
