"""Reprise du relais avec horloge, processus et service audio fictifs."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import Mock, call, patch
from urllib.error import HTTPError, URLError

import alexa_pc as pc
import memoire_pc as mem
import surveillance_pc as auto


class Horloge:
    def __init__(self):
        self.instant = 0

    def monotonic(self):
        return self.instant

    def sleep(self, secondes):
        self.instant += secondes
        if self.instant > 100_000:
            raise AssertionError("Boucle sans arrêt en temps simulé")


class TestSurveillance(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("Processus interdit")))
        self.racine = Path(self.enterContext(TemporaryDirectory())) / "pc"
        self.racine.mkdir()
        self.temps = Horloge()
        for module in (auto, pc):
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.racine))
            self.enterContext(patch.object(module, "time", self.temps))
        self.profil = {
            "adresse": "192.168.10.8", "jeton": "jeton-fictif", "serveur": "foyer-fictif",
            "skill": "skill-fictive", "compte": "compte-fictif",
            "natif": {"sortie": "sortie-test", "client": "client-test", "lecteur": "pc-test"},
        }
        self.vm = self.enterContext(patch.object(auto, "adresse_vm", return_value=self.profil["adresse"]))
        self.enregistrer = self.enterContext(patch.object(auto, "enregistrer_profil"))
        self.acces = self.enterContext(patch.object(auto, "assurer_acces"))
        self.routage = self.enterContext(patch.object(auto, "verifier_routage", return_value=True))
        self.service = self.enterContext(patch.object(auto, "MusicAssistant")).return_value
        self.service.return_value = {
            "available": True, "player_id": "pc-test", "provider": "sendspin",
            "device_info": {"identifiers": {"uuid": "client-test"}},
        }
        self.ouvrir = self.enterContext(patch.object(pc, "urlopen"))
        self.demarrer = self.enterContext(patch.object(auto, "demarrer"))
        self.demarrer.return_value.poll.return_value = None
        self.sortie = self.enterContext(patch.object(auto, "verifier_sortie"))
        self.garde = auto.Surveillance(self.profil, Mock())

    def test_serveur_deja_installe_identifie_sans_demarrer_de_vm(self):
        self.profil["serveur_externe"] = True
        self.garde.verifier_audio()
        self.vm.assert_not_called()
        self.service.verifier_serveur.assert_called_with(self.profil["serveur"])
        self.service.verifier_serveur.side_effect = auto.ErreurPC("Le serveur a changé.")
        self.service.reset_mock()
        for _ in range(2):
            with self.assertRaises(auto.ErreurPC):
                self.garde.verifier_audio()
        self.vm.assert_not_called()
        self.service.assert_not_called()

    def test_sans_minuterie_jusqu_a_arret_volontaire(self):
        (self.racine / "cloudflared.exe").touch()
        self.enterContext(patch.object(pc, "node_pc", return_value="node-fictif"))
        self.enterContext(patch.object(pc, "runtime_alexa", return_value=self.racine.parent))
        self.enterContext(patch.object(pc, "enregistrer_profil"))
        self.enterContext(patch.object(pc, "changer_service"))
        restauration = self.enterContext(patch.object(pc, "restaurer"))
        restauration.side_effect = lambda p: p.pop("temporaire")
        relais, pont = Mock(), Mock()
        relais.poll.return_value = pont.poll.return_value = None
        lancer = self.enterContext(patch.object(pc, "_demarrer", side_effect=[
            (relais, "1234"), (pont, "https://tunnel.invalid")]))

        def repondre(requete, timeout):
            self.assertEqual(requete.data, b"{}")
            if self.temps.instant >= 9_000:
                self.garde.arret.touch()
            raise self.enterContext(HTTPError(requete.full_url, 400, "Rejet attendu", {}, None))

        self.ouvrir.side_effect = repondre
        self.garde.executer(pc.session)
        self.assertGreaterEqual(self.temps.instant, 9_000)
        self.assertEqual(self.garde.connexions, 1)
        self.assertEqual(lancer.call_count, 2)
        self.demarrer.assert_called_once()
        self.acces.assert_called_once()
        restauration.assert_called_once()
        pont.terminate.assert_called_once()
        relais.terminate.assert_called_once()
        diagnostic = (self.racine / "automatique.json").read_text(encoding="utf-8")
        self.assertEqual(json.loads(diagnostic)["etat"], "arrêté")
        self.assertNotIn("jeton-fictif", diagnostic)
        self.assertNotIn("tunnel.invalid", diagnostic)

    def test_perte_du_tunnel_et_reconnexion_sans_relancer_le_lecteur(self):
        pont, relais = Mock(), Mock()
        pont.poll.return_value = relais.poll.return_value = None
        refus = self.enterContext(HTTPError("https://tunnel.invalid", 400, "Rejet attendu", {}, None))
        self.ouvrir.side_effect = [URLError("hors ligne"), refus] + [URLError("panne")] * 3
        depart = []

        def session(profil, duree, rattacher, surveillance):
            self.assertIsNone(duree)
            depart.append(self.temps.instant)
            surveillance.connecte()
            if len(depart) == 1:
                pc._surveiller_tunnel(pont, relais, "https://tunnel.invalid", duree, surveillance)
            else:
                surveillance.arret.touch()

        self.garde.executer(session)
        self.assertEqual(self.ouvrir.call_count, 5)
        self.assertEqual(depart[1] - depart[0], 5 * 60 + 5)
        self.demarrer.assert_called_once()
        self.acces.assert_called_once()

    def test_temporisation_bornee_et_arret_pendant_la_reprise(self):
        self.vm.side_effect = pc.ErreurPC("VM indisponible")
        session = Mock()
        pauses = []

        def patienter(secondes):
            pauses.append(secondes)
            if len(pauses) == 8:
                self.garde.arret.touch()

        self.garde.attendre = patienter
        self.garde.executer(session)
        self.assertEqual(pauses, [5, 10, 20, 40, 80, 160, 180, 180])
        self.demarrer.assert_not_called()
        session.assert_not_called()

    def test_salon_reseau_sans_lecteur_windows(self):
        self.profil.pop("natif")
        self.profil["pieces"] = {"Salon": {"cle": "a" * 64, "lecteur": "enceinte-fictive",
                                          "nom": "Enceinte fictive", "plafond": 5}}
        session = Mock(side_effect=lambda *args: self.garde.arret.touch())
        self.garde.executer(session)
        session.assert_called_once()
        self.vm.assert_called_once()
        self.acces.assert_called_once()
        self.service.verifier_serveur.assert_called_with("foyer-fictif")
        self.demarrer.assert_not_called()
        self.sortie.assert_not_called()

    def test_minuteries_actives_pendant_reconnexion_et_arret_du_fil(self):
        self.profil["qobuz"] = "qobuz--fictif"
        self.enterContext(patch.object(mem, "dossier_pc", return_value=self.racine))
        self.enterContext(patch.object(mem, "_INTERVALLE", 0.01))
        self.vm.side_effect = pc.ErreurPC("VM indisponible")
        signal = threading.Event()
        def attente(_):
            self.assertTrue(mem._surveillance_active())
            (self.racine / "memoire.dpapi").touch()
            self.assertTrue(signal.wait(2))
            self.garde.arret.touch()
        self.garde.attendre = attente
        session = Mock()
        with patch.object(mem, "verifier_minuteries", side_effect=lambda *_: signal.set()):
            self.garde.executer(session)
        self.assertFalse(mem._surveillance_active())
        session.assert_not_called()
        self.service.assert_not_called()

    def test_configuration_mixte_conserve_le_controle_du_pc(self):
        self.profil["pieces"] = {
            "Salon": {"cle": "a" * 64, "lecteur": "enceinte-fictive", "nom": "Enceinte", "plafond": 5},
            "Cuisine": {"cle": "pc", "nom": "Ce PC", "plafond": 4}}
        self.garde.verifier_audio()
        self.demarrer.assert_called_once()
        self.sortie.assert_called_once()

    def test_arret_explicite_pendant_la_reprise_du_tunnel_fixe(self):
        self.profil.update(tunnel={"hote": "maison.example.org"}, temporaire={"uri": "https://maison.example.org"})
        self.vm.side_effect = pc.ErreurPC("VM indisponible")
        self.garde.attendre = lambda _: self.garde.arret.touch()
        with patch.object(auto, "restaurer", side_effect=lambda p: p.pop("temporaire")) as retour:
            self.garde.executer(Mock())
        retour.assert_called_once_with(self.profil)
        self.assertNotIn("temporaire", self.profil)

    def test_coupure_windows_conserve_le_point_fixe(self):
        self.profil.update(tunnel={"hote": "maison.example.org"}, temporaire={"uri": "https://maison.example.org"})
        with patch.object(auto, "restaurer") as retour, self.assertRaises(SystemExit):
            self.garde.executer(Mock(side_effect=SystemExit))
        retour.assert_not_called()
        self.assertIn("temporaire", self.profil)

    def test_mauvais_serveur_ne_recoit_aucune_commande(self):
        self.vm.return_value = "192.168.10.9"
        self.service.verifier_serveur.side_effect = pc.ErreurPC("Serveur différent")
        with self.assertRaises(pc.ErreurPC):
            self.garde.verifier_audio()
        self.service.verifier_serveur.assert_called_once_with("foyer-fictif")
        self.assertEqual(self.profil["adresse"], "192.168.10.8")
        self.enregistrer.assert_not_called()
        self.acces.assert_not_called()
        self.demarrer.assert_not_called()
        self.service.assert_not_called()

    def test_perte_et_reprise_du_lecteur_lie(self):
        self.garde.verifier_audio()
        self.garde.connecte()
        ancien = self.garde.lecteur
        ancien.poll.return_value = 1
        nouveau = Mock()
        nouveau.poll.return_value = None
        self.demarrer.return_value = nouveau
        self.temps.sleep(21)
        self.garde.surveiller_audio()
        self.assertIs(self.garde.lecteur, nouveau)
        self.assertEqual(self.demarrer.call_args_list,
                         [call("192.168.10.8", "sortie-test", self.garde.rattacher)] * 2)
        self.assertEqual(self.garde.connexions, 1)
        self.acces.assert_called_once()
        self.service.assert_called_with("players/get", player_id="pc-test")
        self.service.return_value["device_info"]["identifiers"]["uuid"] = "autre"
        with self.assertRaises(pc.ErreurPC):
            self.garde.verifier_audio()

    def test_echec_entretien_ne_cree_pas_de_boucle(self):
        self.acces.side_effect = [pc.ErreurPC("Indisponible"), False, False]
        self.garde.verifier_audio()
        self.assertFalse(self.garde.acces)
        self.temps.sleep(1800)
        self.garde.verifier_audio()
        self.acces.assert_called_once()
        self.temps.sleep(1800)
        self.garde.verifier_audio()
        self.assertTrue(self.garde.acces)
        self.garde.verifier_audio()
        self.assertEqual(self.acces.call_count, 2)
        self.temps.sleep(86400)
        self.garde.verifier_audio()
        self.assertEqual(self.acces.call_count, 3)
        self.demarrer.assert_called_once()

    def test_attendre_la_reponse_reelle_sans_recreer_le_tunnel(self):
        self.routage.side_effect = [False, pc.ErreurPC("attente"), True]
        self.garde.verifier_audio()
        self.garde.connecte()
        self.assertFalse(self.garde.routage)
        self.temps.sleep(21)
        self.garde.surveiller_audio()
        self.assertFalse(self.garde.routage)
        self.temps.sleep(21)
        self.garde.surveiller_audio()
        self.assertEqual(self.routage.call_count, 2)
        self.temps.sleep(21)
        self.garde.surveiller_audio()
        self.assertTrue(self.garde.routage)
        self.temps.sleep(3600)
        self.garde.surveiller_audio()
        self.assertEqual(self.routage.call_count, 3)
        self.assertEqual(self.garde.connexions, 1)
        self.demarrer.assert_called_once()
