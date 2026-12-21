"""Accès d’intégration simulé. Aucun jeton réel ni requête au foyer."""
import base64
import copy
import json
import unittest
from unittest.mock import Mock, patch

import acces_pc as pc


class TestAccesPC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.horloge = self.enterContext(patch.object(pc, "time"))
        self.horloge.time.return_value = 100 * pc.JOUR
        self.profil = {"jeton": "oauth-fictif", "serveur": "foyer", "adresse": "192.168.10.8",
                       "lecteur": "pc", "temporaire": {"uri": "https://exemple.invalid"}}
        self.disque = copy.deepcopy(self.profil)
        self.sauver = self.enterContext(patch.object(pc, "enregistrer_profil", side_effect=self.ecrire))
        self.connexion = self.enterContext(patch.object(pc, "MusicAssistant", side_effect=self.service))
        self.liste = [{"token_id": "autre", "name": pc.PREFIXE + "autre", "user_id": "moi",
                       "is_long_lived": True}]
        self.creations = 0
        self.revocations = []
        self.panne = None

    def ecrire(self, profil):
        if self.panne == "disque" and self.disque["jeton"] != profil["jeton"]:
            raise OSError("information fictive privée")
        self.disque = copy.deepcopy(profil)

    def service(self, adresse, jeton):
        self.assertEqual(adresse, self.profil["adresse"])
        instance = Mock()
        instance.verifier_serveur.return_value = "autre" if self.panne == "ip" else "foyer"

        def repondre(commande, **args):
            instance.verifier_serveur.assert_called_once_with("foyer")
            if commande == "auth/me":
                return {"user_id": "autre" if self.panne == "compte" and jeton != "oauth-fictif" else "moi"}
            if commande == "auth/tokens":
                self.assertEqual(args, {})
                return [] if self.panne == "registre" else copy.deepcopy(self.liste)
            if commande == "auth/token/create":
                self.assertEqual(set(args), {"name"})
                self.assertIn("tentative", self.disque["acces_ma"])
                self.creations += 1
                identifiant = f"integration-{self.creations}"
                self.liste.append({"token_id": identifiant, "name": args["name"], "user_id": "moi",
                                   "is_long_lived": True})
                if self.panne == "reponse":
                    raise TimeoutError("information fictive privée")
                champs = {"jti": identifiant, "token_name": args["name"], "sub": "moi",
                          "is_long_lived": self.panne != "court",
                          "exp": self.horloge.time() + 365 * pc.JOUR}
                charge = base64.urlsafe_b64encode(json.dumps(champs).encode()).decode().rstrip("=")
                return "fictif." + charge + ".fictif"
            self.assertEqual(commande, "auth/token/revoke")
            self.assertEqual(jeton, self.disque["jeton"])
            self.assertNotEqual(args["token_id"], self.disque["acces_ma"]["id"])
            if self.panne == "retrait":
                raise pc.ErreurPC("Échec du retrait")
            self.revocations.append(args["token_id"])

        instance.side_effect = repondre
        return instance

    def test_premiere_creation_rotation_et_preservation_du_profil(self):
        self.assertTrue(pc.assurer_acces(self.profil))
        self.assertEqual(self.profil, self.disque)
        self.assertNotEqual(self.profil["jeton"], "oauth-fictif")
        self.assertEqual(self.revocations, [])
        self.assertEqual(self.profil["temporaire"]["uri"], "https://exemple.invalid")
        self.horloge.time.return_value += 334 * pc.JOUR
        self.connexion.reset_mock()
        self.assertFalse(pc.assurer_acces(self.profil))
        self.connexion.assert_not_called()
        self.horloge.time.return_value += pc.JOUR
        self.assertTrue(pc.assurer_acces(self.profil))
        self.assertEqual(self.creations, 2)
        self.assertEqual(self.revocations, ["integration-1"])
        self.assertEqual(self.profil, self.disque)
        self.assertNotIn("retrait", self.profil["acces_ma"])

    def test_changement_ip_ou_serveur_manquant(self):
        self.panne = "ip"
        with self.assertRaises(pc.ErreurPC):
            pc.assurer_acces(self.profil)
        self.profil["serveur"] = ""
        with self.assertRaises(pc.ErreurPC):
            pc.assurer_acces(self.profil)
        self.sauver.assert_not_called()
        self.assertEqual(self.creations, 0)

    def test_pas_de_remplacement_ni_de_creation_en_boucle(self):
        for panne in ("compte", "registre", "court", "reponse", "disque"):
            with self.subTest(panne=panne):
                self.profil.pop("acces_ma", None)
                avant = self.creations
                self.panne = panne
                with self.assertRaises(pc.ErreurPC) as erreur:
                    pc.assurer_acces(self.profil)
                self.assertNotIn("fictive", str(erreur.exception))
                self.panne = None
                self.assertEqual(self.disque["jeton"], "oauth-fictif")
                self.assertEqual(self.profil, self.disque)
                for avance in (0, 2):
                    self.horloge.time.return_value += avance * pc.JOUR
                    with self.assertRaises(pc.ErreurPC):
                        pc.assurer_acces(self.profil)
                self.assertEqual(self.creations, avant + 1)
                self.assertEqual(self.revocations, [])

    def test_retrait_repris_sans_recreer_de_jeton(self):
        pc.assurer_acces(self.profil)
        self.horloge.time.return_value += 340 * pc.JOUR
        self.panne = "retrait"
        with self.assertRaises(pc.ErreurPC):
            pc.assurer_acces(self.profil)
        self.assertEqual(self.disque["acces_ma"]["id"], "integration-2")
        self.panne = None
        self.assertFalse(pc.assurer_acces(self.profil))
        self.assertEqual(self.revocations, ["integration-1"])
        self.assertEqual(self.creations, 2)

    def test_pas_de_retrait_sur_le_nom_seul_ou_sur_un_autre_compte(self):
        pc.assurer_acces(self.profil)
        self.horloge.time.return_value += 340 * pc.JOUR
        self.liste[-1]["user_id"] = "autre"
        self.liste[0]["name"] = self.profil["acces_ma"]["nom"]
        self.assertTrue(pc.assurer_acces(self.profil))
        self.assertEqual(self.revocations, [])
