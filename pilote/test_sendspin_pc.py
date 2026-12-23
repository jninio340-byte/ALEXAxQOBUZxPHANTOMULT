"""Appairage et commandes du lecteur autonome, sans appareil ni compte."""
import unittest
from unittest.mock import Mock, call, patch

import alexa_pc
import sendspin_pc as audio
from controle_pc import Refus, commande_pc


NATIF = {"client": "client-fictif", "serveur": "serveur-fictif", "lecteur": "pc-fictif",
         "sortie": "portaudio:directsound:Sortie fictive"}
PROFIL = {"adresse": "192.168.10.8", "jeton": "jeton-fictif", "serveur": "ma-fictif",
          "lecteur": "web-fictif", "skill": "skill-fictive", "compte": "a" * 64,
          "qobuz": "qobuz--fictif"}
STATUT = {"connected": "1", "trust": "paired", "paired_servers": "1", "input_streaming": "0",
          "client_id": NATIF["client"], "server_id": NATIF["serveur"], "output": NATIF["sortie"],
          "player_volume": "4"}
APPAREIL = {"model": "sendspin-cli", "manufacturer": "sendspin-cpp-cli",
            "identifiers": {"uuid": NATIF["client"]}}
LECTEUR = {"name": "Salon", "provider": "sendspin", "type": "player", "device_info": APPAREIL,
           "player_id": NATIF["lecteur"], "available": True, "enabled": True,
           "volume_level": 4, "playback_state": "paused", "needs_setup": False}
WEB = dict(LECTEUR, player_id=PROFIL["lecteur"], device_info={"model": "Web Player"})
AUTRE = dict(LECTEUR, player_id="autre", device_info=dict(APPAREIL, identifiers={"uuid": "autre"}))
FORMULAIRE = {"type": "form", "step_id": "enter_dynamic_pin", "flow_id": "flux-fictif"}


class TestSendspinPC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch.object(audio, "time"))
        self.etat = self.enterContext(patch.object(audio, "etat", return_value=STATUT))
        self.controle = self.enterContext(patch.object(audio, "_controle"))
        self.sauver = self.enterContext(patch.object(audio, "enregistrer_profil"))
        self.service = self.enterContext(patch.object(audio, "MusicAssistant")).return_value
        self.demarrer = self.enterContext(patch.object(audio, "demarrer"))
        self.demarrer.return_value.poll.return_value = None

    def test_selection_par_uuid_unique_meme_si_les_noms_coincident(self):
        self.service.return_value = [WEB, AUTRE, LECTEUR]
        self.assertEqual(audio._player(self.service, NATIF["client"]), LECTEUR)
        for liste in ([WEB, AUTRE], [LECTEUR, dict(LECTEUR, player_id="doublon")],
                      [dict(LECTEUR, provider="airplay")], [dict(LECTEUR, type="group")]):
            with self.subTest(liste=liste), self.assertRaises(audio.ErreurPC):
                audio._player(Mock(return_value=liste), NATIF["client"])

    def test_appairage_confirme_aux_deux_extremites_et_volume_abaisse(self):
        attente = dict(STATUT, trust="unpaired", paired_servers="0", player_volume="80")
        self.etat.side_effect = [attente, dict(attente, pairing_server_id=NATIF["serveur"],
                                              pairing_code="012345"), STATUT]
        self.service.side_effect = [[WEB, AUTRE, dict(LECTEUR, available=False, needs_setup=True)],
                                    {"type": "progress", "flow_id": "flux-fictif"},
                                    FORMULAIRE, {}, [AUTRE, LECTEUR]]
        audio.associer_lecteur(PROFIL, NATIF["sortie"], Mock())
        self.service.verifier_serveur.assert_called_once_with(PROFIL["serveur"])
        self.controle.assert_called_once_with("player-vol", "4")
        self.assertEqual(self.service.call_args_list[1:4], [
            call("config/players/setup", player_id=NATIF["lecteur"]),
            call("config/flows/get", flow_id="flux-fictif"),
            call("config/flows/submit", flow_id="flux-fictif", values={"pairing_pin": "012345"})])
        self.sauver.assert_called_once_with(dict(PROFIL, natif=NATIF))

    def test_autorisation_100_limitee_a_la_sortie_associee(self):
        self.service.return_value = [LECTEUR]
        for ancienne, maximum in ((NATIF, 100), (dict(NATIF, sortie="Autre"), 5)):
            profil = dict(PROFIL, natif=ancienne, sorties_100=["pc", "a"*64],
                          pieces={"Bureau": dict(cle="pc", plafond=100)})
            audio.associer_lecteur(profil, NATIF["sortie"], Mock())
            garde = self.sauver.call_args.args[0]
            self.assertEqual(garde["pieces"]["Bureau"]["plafond"], maximum)
            self.assertEqual("pc" in garde["sorties_100"], maximum == 100)
            self.assertIn("a"*64, garde["sorties_100"])

    def test_aucun_code_transmis_a_un_autre_client_ou_serveur(self):
        attente = dict(STATUT, trust="unpaired", paired_servers="0",
                       pairing_code="123456", pairing_server_id=NATIF["serveur"])
        for changement in ({"client_id": "autre"}, {"pairing_server_id": "autre"},
                           {"pairing_code": "12345"}, {"pairing_code": "abcdef"}):
            with self.subTest(changement=changement):
                self.etat.return_value = dict(attente, **changement)
                service = Mock(return_value=FORMULAIRE)
                with self.assertRaises(audio.ErreurPC):
                    audio._appairer(service, NATIF["lecteur"], NATIF)
                service.assert_called_once_with("config/players/setup", player_id=NATIF["lecteur"])

    def test_aucun_profil_si_sortie_ou_appairage_incorrect(self):
        self.service.return_value = [LECTEUR]
        for changement in ({"output": "autre"}, {"input_streaming": "1"}, {"trust": "refused"},
                           {"paired_servers": "2"}, {"player_volume": "25"}):
            with self.subTest(changement=changement), self.assertRaises(audio.ErreurPC):
                self.etat.return_value = dict(STATUT, **changement)
                audio.associer_lecteur(PROFIL, NATIF["sortie"], Mock())
        self.sauver.assert_not_called()

    def test_commande_du_profil_natif_sans_repli_web(self):
        demande = {"type": "IntentRequest", "compte": PROFIL["compte"], "skill": PROFIL["skill"],
                   "intent": {"name": "ReprendreSalon"}}
        with patch.object(alexa_pc, "charger_profil", return_value=dict(PROFIL, natif=NATIF)), \
                patch.object(alexa_pc, "MusicAssistant", return_value=self.service):
            for changement in ({"connected": "0"}, {"server_id": "autre"}, {"client_id": "autre"},
                               {"output": "autre"}, {"trust": "unpaired"}, {"paired_servers": "2"}):
                with self.subTest(changement=changement):
                    self.etat.return_value = dict(STATUT, **changement)
                    alexa_pc.traiter(demande)
                    self.service.assert_not_called()
            self.etat.return_value = STATUT
            self.service.side_effect = [LECTEUR, None]
            alexa_pc.traiter(demande)
            self.assertEqual(self.service.call_args_list, [
                call("players/get", player_id=NATIF["lecteur"]),
                call("player_queues/play", queue_id=NATIF["lecteur"])])

    def test_reprise_refuse_un_autre_appareil_ou_un_volume_dangereux(self):
        for changement in ({"device_info": WEB["device_info"]}, {"device_info": AUTRE["device_info"]},
                           {"device_info": dict(APPAREIL, manufacturer="autre")},
                           {"player_id": "autre"}, {"needs_setup": True}, {"volume_level": 6},
                           {"volume_level": None}, {"group_members": [NATIF["lecteur"], "autre"]}):
            with self.subTest(changement=changement):
                service = Mock(return_value=dict(LECTEUR, **changement))
                with self.assertRaises(Refus):
                    commande_pc(service, NATIF["lecteur"], PROFIL["qobuz"],
                                {"name": "ReprendreSalon"}, client_natif=NATIF["client"])
                service.assert_called_once_with("players/get", player_id=NATIF["lecteur"])
