"""Import de pièces depuis des modèles et des serveurs Home Assistant fictifs."""
from http.client import HTTPException
import json
import unittest
from unittest.mock import patch

from connexion_pc import ErreurPC
import zones_ha as ha


IP = "192.168.10.8"
PROFIL = {"adresse": IP, "serveur": "foyer-fictif", "jeton": "jeton-ma-fictif"}
JETON = "jeton-ha-fictif"


class ImportZones(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.ma = self.enterContext(patch.object(ha, "MusicAssistant"))
        self.verifier = self.ma.return_value.verifier_serveur
        self.verifier.return_value = PROFIL["serveur"]
        self.http = self.enterContext(patch.object(ha, "HTTPConnection"))
        self.connexion = self.http.return_value
        self.reponse = self.connexion.getresponse.return_value
        self.reponse.status = 200
        self.reponse.read.return_value = '["Salle à manger", "Entrée"]'.encode()

    def test_collage_local_sans_jeton_ni_requete(self):
        noms = ["  Salle   à manger ", "Salle-a-manger", "Entrée", "ENTREE", "Bureau",
                "Chambre d’amis", None, 2, "1234", "", ["Salon"], "<tag>", "x"*49]
        self.assertEqual(ha.importer_zones(None, json.dumps(noms)),
                         ["Bureau", "Chambre d'amis", "Entrée", "Salle à manger"])
        self.assertEqual(ha.importer_zones(None, " [] "), [])
        chambres = [f"Chambre {i}" for i in range(250)]
        self.assertCountEqual(ha.importer_zones(None, json.dumps(chambres)), chambres)
        for saisie in (JETON, "", None, 1, "null", "{}", '"Entrée"', "[{}]", "[] "*100000,
                       ha.MODELE_ZONES, "["*2000):
            with self.subTest(saisie=type(saisie)), self.assertRaises(ErreurPC) as erreur:
                ha.importer_zones(PROFIL, saisie)
            self.assertNotIn(JETON, str(erreur.exception))
        self.ma.assert_not_called()
        self.http.assert_not_called()

    def test_jeton_explicite_limite_au_serveur_associe(self):
        for port in (80, 8123):
            with self.subTest(port=port):
                self.ma.reset_mock()
                self.http.reset_mock()
                profil = PROFIL.copy()
                noms = ha.importer_zones(profil, JETON, port, True)
                self.assertEqual(profil, PROFIL)
                self.assertEqual(noms, ["Entrée", "Salle à manger"])
                self.ma.assert_called_once_with(IP)
                self.verifier.assert_called_once_with(PROFIL["serveur"])
                self.http.assert_called_once_with(IP, port, timeout=8)
                self.connexion.request.assert_called_once()
                methode, chemin, donnees, entetes = self.connexion.request.call_args.args
                self.assertEqual((methode, chemin), ("POST", "/api/template"))
                self.assertEqual(json.loads(donnees), {"template": ha.MODELE_ZONES})
                self.assertEqual(entetes, {"Authorization": "Bearer " + JETON,
                                            "Content-Type": "application/json"})
                self.connexion.close.assert_called_once()

    def test_refus_avant_exposition_du_jeton(self):
        for port in (443, 8095, 0, "8123", 80.0, False):
            with self.subTest(port=port), self.assertRaises(ErreurPC):
                ha.importer_zones(PROFIL, JETON, port, True)
        for adresse in (123, None, "127.0.0.1", "203.0.113.4", "https://example.org", "10.0.0.8:80"):
            with self.subTest(adresse=adresse), self.assertRaises(ErreurPC):
                ha.importer_zones(dict(PROFIL, adresse=adresse), JETON, par_jeton=True)
        for jeton in (None, " ", "Bearer " + JETON, "a\nX: b", '["Salon"]', "a"*8193):
            with self.subTest(type_jeton=type(jeton)), self.assertRaises(ErreurPC):
                ha.importer_zones(PROFIL, jeton, par_jeton=True)
        for flag in (1, "true", None):
            with self.assertRaises(ErreurPC):
                ha.importer_zones(PROFIL, JETON, par_jeton=flag)
        with self.assertRaises(ErreurPC):
            ha.importer_zones(dict(PROFIL, serveur=""), JETON, par_jeton=True)
        self.ma.assert_not_called()
        self.verifier.return_value = "autre-foyer"
        with self.assertRaises(ErreurPC):
            ha.importer_zones(PROFIL, JETON, par_jeton=True)
        self.http.assert_not_called()

    def test_aucune_redirection_repetition_ou_divulgation(self):
        for statut, corps in ((302, b""), (401, b""), (403, b""), (500, b""),
                              (200, JETON.encode()), (200, json.dumps([JETON]).encode()),
                              (200, b"\xff"), (200, b"x"*(ha._LIMITE + 1)),
                              (200, HTTPException(JETON)), (200, TimeoutError(JETON))):
            with self.subTest(statut=statut, type_corps=type(corps)):
                self.http.reset_mock()
                self.reponse.status = statut
                self.reponse.read.side_effect = [corps]
                with self.assertRaises(ErreurPC) as erreur:
                    ha.importer_zones(PROFIL, JETON, par_jeton=True)
                self.assertNotIn(JETON, str(erreur.exception))
                self.assertNotIn(PROFIL["jeton"], str(erreur.exception))
                self.http.assert_called_once()
                self.connexion.request.assert_called_once()
                self.connexion.close.assert_called_once()
