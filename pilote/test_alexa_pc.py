"""Entrée Alexa du relais PC, avec comptes et lecteurs entièrement fictifs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch
from urllib.error import HTTPError, URLError

import alexa_pc as pc


PROFIL = {
    "skill": "amzn1.ask.skill.exemple", "compte": "a" * 64, "adresse": "192.168.10.8",
    "jeton": "jeton-fictif", "lecteur": "pc-fictif", "qobuz": "qobuz--fictif", "serveur": "ma-fictif",
}
LECTEUR = {"player_id": PROFIL["lecteur"], "provider": "sendspin", "type": "player",
           "available": True, "enabled": True, "device_info": {"model": "Web Player"}}
SOURCE = {"domain": "qobuz", "instance_id": PROFIL["qobuz"], "available": True}


class TestDemarragePC(unittest.TestCase):
    def setUp(self):
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(pc, "dossier_pc", return_value=self.racine))
        self.ouvrir = self.enterContext(patch.object(pc, "urlopen"))
        self.attente = self.enterContext(patch.object(pc.time, "sleep"))

    def test_sonde_anonyme_refuse_un_succes(self):
        with self.assertRaises(pc.ErreurPC):
            pc.verifier_route("https://exemple.invalid/alexa")
        self.ouvrir.assert_called_once()
        self.attente.assert_not_called()

    def test_annulation_pendant_attente_dns(self):
        self.ouvrir.side_effect = URLError("indisponible")
        self.attente.side_effect = lambda _: (self.racine / "arreter").touch()
        with self.assertRaisesRegex(pc.ErreurPC, "Arrêt demandé"):
            pc.verifier_route("https://exemple.invalid/alexa")
        self.ouvrir.assert_called_once()

    def test_refus_attendu_du_relais(self):
        self.ouvrir.side_effect = HTTPError("https://exemple.invalid", 400, "Refus", {}, None)
        pc.verifier_route("https://exemple.invalid/alexa")
        self.ouvrir.assert_called_once()
        self.attente.assert_not_called()

    def test_dns_temporaire_lent_puis_rejet_confirme(self):
        url = "https://exemple.trycloudflare.com/alexa/fictif"
        self.ouvrir.side_effect = ([URLError(pc.socket.gaierror())] * 55
                                   + [HTTPError(url, 400, "Refus", {}, None)])
        pc.verifier_route(url)
        self.assertEqual(self.ouvrir.call_count, 56)
        self.assertEqual(self.attente.call_count, 55)

    def test_attente_bornee_et_limitee_au_dns_temporaire(self):
        for domaine, erreur, essais in (("exemple.trycloudflare.com", pc.socket.gaierror(), 150),
                                         ("exemple.trycloudflare.com", TimeoutError(), 45),
                                         ("exemple.invalid", pc.socket.gaierror(), 45)):
            with self.subTest(domaine=domaine, erreur=erreur):
                self.ouvrir.reset_mock()
                self.ouvrir.side_effect = URLError(erreur)
                with self.assertRaises(pc.ErreurPC):
                    pc.verifier_route("https://" + domaine + "/alexa/fictif")
                self.assertEqual(self.ouvrir.call_count, essais)


class TestDialoguePC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.profil = self.enterContext(patch.object(pc, "charger_profil", return_value=PROFIL.copy()))
        self.ecriture = self.enterContext(patch.object(pc, "enregistrer_profil"))
        self.api = self.enterContext(patch.object(pc, "MusicAssistant"))
        self.controle = self.enterContext(patch.object(pc, "commande_pc"))

    def tearDown(self):
        self.ecriture.assert_not_called()

    def test_piece_explicite_sans_repli_sur_derniere_piece_ou_echo(self):
        profil = dict(PROFIL, piece_explicite=True, zones_alexa=["Salon", "Cuisine"])
        with patch("commandes_pc.modele_actuel", return_value=True), patch("commandes_pc.executer_voix") as ordre:
            for piece_echo in (None, "Cuisine"):
                with self.assertRaisesRegex(pc.Refus, "Précisez"):
                    pc._commande_dialogue(profil, {"name": "PauseIci"}, piece_echo)
            self.api.assert_not_called()
            ordre.assert_not_called()
            pc._commande_dialogue(profil, {"name": "PauseSalon"}, None)
            self.assertEqual(ordre.call_args.args[2]["zone"], "Salon")

    def test_attente_seulement_pour_la_lecture_individuelle_et_le_mode_relais(self):
        profil = dict(PROFIL, zones_alexa=["Salon", "Cuisine"])
        signal = Mock()
        with patch("commandes_pc.modele_actuel", return_value=True), patch("commandes_pc.executer_voix"), \
                patch("modele_pieces.decoder") as decoder:
            for action, zone, attendu in (("Titre", "Salon", True), ("Album", "Salon", True),
                                           ("Playlist", "Salon", True), ("Musique", "Salon", True),
                                           ("Artiste", "Salon", True), ("Pause", "Salon", False),
                                           ("Transferer", "Salon", False), ("Titre", "*", False)):
                decoder.return_value = {"action": action, "zone": zone}
                pc._commande_dialogue(profil, {"name": "Test"}, None, signal)
                self.assertEqual(self.api.call_args.kwargs, {"lecture_envoyee": signal} if attendu else {})
            decoder.return_value = {"action": "Album", "zone": "Salon"}
            pc._commande_dialogue(profil, {"name": "Test"}, None)
            self.assertEqual(self.api.call_args.kwargs, {})
            signal.assert_not_called()

    def test_signal_interne_sans_identifiants(self):
        with patch.object(pc.sys, "stderr") as flux:
            pc._signaler_lecture(True)
            pc._signaler_lecture(False)
        self.assertEqual(flux.buffer.write.call_args_list,
                         [call(b"STUDIO_LECTURE_1\n"), call(b"STUDIO_LECTURE_0\n")])
        self.assertEqual(flux.buffer.flush.call_count, 2)

    def envoyer(self, nom="PauseSalon", **champs):
        demande = {"skill": PROFIL["skill"], "compte": PROFIL["compte"],
                   "type": "IntentRequest", "intent": {"name": nom}}
        reponse = pc.traiter({**demande, **champs})
        self.assertEqual(reponse["version"], "1.0")
        for prive in PROFIL.values():
            self.assertNotIn(prive, json.dumps(reponse, ensure_ascii=False))
        return reponse["response"]

    def test_accueil_aide_fermeture_sans_lecture(self):
        for reponse in (self.envoyer(type="LaunchRequest"), self.envoyer("AMAZON.HelpIntent"),
                        self.envoyer("AMAZON.FallbackIntent")):
            self.assertFalse(reponse["shouldEndSession"])
            self.assertTrue(reponse["reprompt"]["outputSpeech"]["text"])
        for nom in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            self.assertTrue(self.envoyer(nom)["shouldEndSession"])
        self.assertEqual(self.envoyer(type="SessionEndedRequest"), {})
        self.api.assert_not_called()
        self.controle.assert_not_called()

    def test_aucun_enrolement_par_une_requete_entrante(self):
        for genre in ("LaunchRequest", "IntentRequest"):
            for invalide in ({"skill": "autre"}, {"skill": None}, {"compte": None},
                             {"compte": "b" * 64}, {"compte": "a" * 63}, {"compte": 1}):
                with self.subTest(genre=genre, champs=invalide):
                    self.assertTrue(self.envoyer(type=genre, **invalide)["shouldEndSession"])
        incomplet = dict(PROFIL, associer_avant=9_999_999_999)
        del incomplet["compte"]
        self.profil.return_value = incomplet
        self.assertTrue(self.envoyer(type="LaunchRequest")["shouldEndSession"])
        self.assertTrue(self.envoyer()["shouldEndSession"])
        self.assertNotIn("compte", incomplet)
        self.api.assert_not_called()
        self.controle.assert_not_called()

    def test_seul_le_profil_local_choisit_la_destination(self):
        self.controle.return_value = "Commande acceptée."
        intention = {"name": "TitreSalon", "slots": {"recherche": {"value": "titre fictif"}}}
        reponse = self.envoyer(intent=intention, adresse="autre", jeton="autre",
                               lecteur="autre", qobuz="autre")
        self.api.assert_called_once_with(PROFIL["adresse"], PROFIL["jeton"])
        self.api.return_value.verifier_serveur.assert_called_once_with(PROFIL["serveur"])
        self.controle.assert_called_once_with(self.api.return_value, PROFIL["lecteur"],
                                              PROFIL["qobuz"], intention)
        self.assertEqual(reponse["outputSpeech"]["text"], "Commande acceptée.")

    def test_refus_et_panne_sans_repetition_ni_detail_prive(self):
        for erreur in (pc.Refus("Volume trop haut."), pc.ErreurPC("Vérifiez le serveur."),
                       TimeoutError(PROFIL["jeton"]), ValueError(PROFIL["adresse"])):
            with self.subTest(erreur=type(erreur)):
                self.controle.reset_mock()
                self.controle.side_effect = erreur
                reponse = self.envoyer()
                self.assertTrue(reponse["shouldEndSession"])
                self.assertTrue(reponse["outputSpeech"]["text"])
                self.controle.assert_called_once()
        self.profil.side_effect = OSError(PROFIL["jeton"])
        self.api.reset_mock()
        self.assertTrue(self.envoyer()["shouldEndSession"])
        self.api.assert_not_called()


class TestSelectionPC(unittest.TestCase):
    def test_filtre_les_autres_appareils_et_catalogues(self):
        lecteurs = [dict(LECTEUR, provider="airplay"), dict(LECTEUR, type="group"),
                    dict(LECTEUR, enabled=False), dict(LECTEUR, available=False),
                    dict(LECTEUR, device_info={"model": "TV"}), LECTEUR]
        sources = [dict(SOURCE, domain="autre"), dict(SOURCE, available=False), SOURCE]
        service = Mock(side_effect=[lecteurs, sources])
        self.assertEqual(pc.identifier(service), (PROFIL["lecteur"], PROFIL["qobuz"]))
        self.assertEqual(service.call_args_list, [call("players/all"), call("providers", provider_type="music")])

    def test_absence_ou_ambiguite_interdit_le_choix(self):
        for lecteurs, sources in (
            ([], [SOURCE]), ([LECTEUR], []),
            ([LECTEUR, dict(LECTEUR, player_id="second-pc")], [SOURCE]),
            ([LECTEUR], [SOURCE, dict(SOURCE, instance_id="qobuz--autre")]),
        ):
            with self.subTest(lecteurs=len(lecteurs), sources=len(sources)), self.assertRaises(pc.ErreurPC):
                pc.identifier(Mock(side_effect=[lecteurs, sources]))
