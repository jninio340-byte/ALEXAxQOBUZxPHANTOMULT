"""Parcours 1.1 du bureau jusqu’au relais, sur un foyer entièrement fictif."""
from contextlib import nullcontext
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch

import alexa_pc
import bureau
from connexion_pc import ErreurPC
from test_bureau import IP, PROFIL, SKILL, SOURCE, piste
from test_pieces_pc import UN, DEUX, choix
from test_tunnel_pc import HOTE, JETON


class Installation(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        (self.dossier / "lecteur.dpapi").touch()
        self.profil = dict(PROFIL, compte="b"*64)
        del self.profil["lecteur"]
        self.api = Mock()
        self.api.verifier_serveur.return_value = PROFIL["serveur"]
        self.api.side_effect = self.reponse
        self.enceintes = [UN.copy(), DEUX.copy()]
        self.titres = [piste(1)]
        for module in (bureau, alexa_pc):
            self.enterContext(patch.object(module, "charger_profil", side_effect=lambda: self.profil.copy()))
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.dossier))
            self.enterContext(patch.object(module, "MusicAssistant", return_value=self.api))
            self.enterContext(patch.object(module, "enregistrer_profil", side_effect=self.sauver))
        self.enterContext(patch("tunnel_pc.enregistrer_profil", side_effect=self.sauver))
        self.enterContext(patch.object(bureau, "verrou", side_effect=lambda **_: nullcontext(True)))
        self.actif = self.enterContext(patch.object(bureau, "relais_actif", return_value=False))

    def sauver(self, profil):
        self.profil = profil.copy()

    def reponse(self, action, **args):
        if action == "providers":
            return [SOURCE]
        if action == "players/all":
            return self.enceintes
        if action == "players/get":
            return next(p for p in self.enceintes if p["player_id"] == args["player_id"])
        if action == "music/search":
            return {"tracks": self.titres}
        if action == "player_queues/get":
            return {"queue_id": args["queue_id"]}
        if action != "player_queues/pause":
            raise AssertionError(action)

    def demande(self, action, **args):
        reponse = bureau.repondre(json.dumps(dict(action=action, **args)).encode())
        texte = json.dumps(reponse)
        for secret in (JETON, PROFIL["jeton"], PROFIL["serveur"], UN["player_id"], DEUX["player_id"]):
            self.assertNotIn(secret, texte)
        return reponse

    def configurer(self):
        lecteurs = self.demande("enceintes")["enceintes"]
        self.assertFalse(lecteurs[0]["disponible"])
        pieces = [choix(lecteurs[1]["cle"]), choix(lecteurs[2]["cle"], 8, "Cuisine")]
        self.assertTrue(self.demande("pieces", pieces=pieces)["ok"])
        self.assertTrue(self.demande("etat")["automatique"])

    def test_association_sans_navigateur_ni_selection_implicite(self):
        with patch.object(alexa_pc, "autoriser", return_value="acces-fictif"), patch("sys.stdout", io.StringIO()):
            alexa_pc.connecter(IP, SKILL, bureau=True)
            self.assertNotIn("lecteur", self.profil)
            self.api.assert_called_once_with("providers", provider_type="music")
            for sources in ([], [SOURCE, SOURCE]):
                self.api.side_effect = [sources]
                with self.assertRaises(ErreurPC):
                    alexa_pc.connecter(IP, SKILL, bureau=True)
            self.api.side_effect = self.reponse
        self.assertFalse(self.demande("demarrer")["ok"])
        self.assertFalse(self.demande("etat")["lecteur"])
        self.configurer()

    def test_piece_commune_au_bureau_et_alexa_sans_contournement_du_plafond(self):
        self.configurer()
        etat = self.demande("etat", piece="Cuisine")
        self.assertEqual((etat["piece"], etat["plafond"], etat["lecteur"]), ("Cuisine", 8, True))
        self.assertEqual(self.demande("etat", piece="inconnue")["piece"], "Salon")
        self.api.reset_mock()
        self.assertFalse(self.demande("commande", intention="VolumeCuisine", valeur=9, plafond=15)["ok"])
        self.api.assert_not_called()
        self.assertTrue(self.demande("commande", intention="PauseCuisine", lecteur=UN["player_id"])["ok"])
        demande = dict(type="IntentRequest", skill=SKILL, compte=self.profil["compte"],
                       intent={"name": "PauseCuisine"}, lecteur=UN["player_id"])
        reponse = alexa_pc.traiter(demande)
        self.assertIn("cuisine", reponse["response"]["outputSpeech"]["text"])
        appels = [call("players/get", player_id=DEUX["player_id"]),
                  call("player_queues/pause", queue_id=DEUX["player_id"])]
        self.assertEqual(self.api.call_args_list, appels * 2)
        self.api.reset_mock()
        alexa_pc.traiter(dict(demande, compte="c"*64))
        self.api.assert_not_called()

    def test_bilan_silencieux_de_chaque_zone_et_du_routage(self):
        self.configurer()
        self.actif.return_value = True
        self.profil["temporaire"] = {"uri": "https://alexa.example.org/exemple"}
        (self.dossier / "automatique.json").write_text(json.dumps({"etat":"connecté"}))
        self.api.reset_mock()
        resultat = self.demande("bilan")
        self.assertTrue(resultat["pret"])
        self.assertEqual([c["nom"] for c in resultat["controles"]],
                         ["Music Assistant", "Qobuz", "Salon", "Cuisine", "Tunnel et Alexa"])
        self.assertEqual([c.args[0] for c in self.api.call_args_list],
                         ["providers", "music/search", "players/get", "players/get"])
        self.titres = []
        self.assertTrue(self.demande("bilan")["pret"])
        self.titres = None
        self.assertFalse(self.demande("bilan")["controles"][1]["ok"])
        self.titres = [piste(1)]
        for champs in (dict(volume_level=9), dict(volume_level=0), dict(volume_muted=True),
                       dict(volume_level=None), dict(available=False)):
            self.enceintes[1] = dict(DEUX, **champs)
            r = self.demande("bilan")
            self.assertFalse(r["pret"])
            self.assertTrue(r["controles"][2]["ok"])
            self.assertFalse(r["controles"][3]["ok"])
        self.enceintes[1] = DEUX
        self.actif.return_value = False
        self.assertFalse(self.demande("bilan")["pret"])
        self.assertTrue(self.demande("etat")["restauration"])
        self.api.verifier_serveur.side_effect = ErreurPC("Indisponible")
        self.api.reset_mock()
        self.assertFalse(self.demande("bilan")["pret"])
        self.api.assert_not_called()

    def test_verrou_et_conservation_du_tunnel_dans_le_profil_uniquement(self):
        with patch.object(bureau, "verrou", return_value=nullcontext(False)):
            self.assertFalse(self.demande("tunnel", fixe=True, hote=HOTE, jeton=JETON)["ok"])
            self.assertFalse(self.demande("pieces", pieces=[choix("pc")])["ok"])
            self.assertNotIn("tunnel", self.profil)
        self.assertTrue(self.demande("tunnel", fixe=True, hote=HOTE, jeton=JETON)["ok"])
        self.configurer()
        etat = self.demande("etat")
        self.assertEqual((etat["fixe"], etat["hote"]), (True, HOTE))
        self.assertNotIn(self.profil["tunnel"]["route"], json.dumps(etat))
        self.assertTrue(self.demande("tunnel", fixe=False)["ok"])
        self.assertNotIn("tunnel", self.profil)
        self.assertIn("Cuisine", self.profil["pieces"])
