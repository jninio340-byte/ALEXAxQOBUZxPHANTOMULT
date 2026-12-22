"""Passerelle d’événements HA testée sans serveur, jeton réel ou matériel."""
import io
import json
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import Mock, patch

import ecoute_ha as ha
from connexion_pc import ErreurPC
from lambda_function import Refus


PROFIL = dict(adresse="192.168.10.8", serveur="serveur-fictif", skill="skill-fictive",
              compte="compte-fictif", qobuz="qobuz--fictif")
CODE = "c"*64
CONFIG = dict(adresse=PROFIL["adresse"], port=8123, jeton="jeton-fictif",
              evenement="studio_maison_" + "a"*32, codes=[CODE])


def ordre(**champs):
    return dict(dict(type="ordre", code=CODE, id="contexte-fictif-1", date=round(time.time()*1000)), **champs)


class EcouteHA(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(ha, "dossier_pc", return_value=self.dossier))
        self.enterContext(patch.object(ha, "node_pc", return_value="node-fictif"))
        self.enterContext(patch.object(ha, "_decalage", return_value=0))
        self.ma = self.enterContext(patch.object(ha, "MusicAssistant")).return_value
        self.ma.verifier_serveur.return_value = PROFIL["serveur"]
        self.lancer = self.enterContext(patch.object(ha.subprocess, "Popen"))
        self.enfant = self.lancer.return_value.__enter__.return_value
        self.enfant.poll.return_value = None
        self.enfant.wait.return_value = 1
        self.profil = PROFIL.copy()
        self.configuration = Mock(return_value=CONFIG)
        self.rattacher, self.executer = Mock(), Mock()
        self.ecoute = ha._Ecoute(self.profil, self.dossier / "arreter", self.rattacher,
                                self.configuration, self.executer)

    def recevoir(self, *messages, config=None):
        file = Queue()
        for message in (*messages, None):
            file.put(message)
        return self.ecoute.traiter(self.enfant, file, config or self.ecoute.parametres())

    def test_pas_de_jeton_hors_de_la_machine_associee(self):
        self.configuration.return_value = None
        self.assertIsNone(self.ecoute.parametres())
        for champs in (dict(adresse="127.0.0.1"), dict(adresse="192.168.10.9"),
                       dict(port="8123"), dict(port=8095), dict(jeton="x\ny"),
                       dict(codes=["inconnu"]), dict(evenement="state_changed")):
            with self.subTest(champs=champs), self.assertRaises(ErreurPC):
                self.configuration.return_value = dict(CONFIG, **champs)
                self.ecoute.parametres()
        self.configuration.return_value = CONFIG
        self.ma.verifier_serveur.return_value = "autre-serveur"
        with self.assertRaises(ErreurPC):
            self.ecoute.connecter(self.ecoute.parametres())
        self.ma.verifier_serveur.assert_called_once_with(PROFIL["serveur"])
        self.lancer.assert_not_called()

    def test_tube_prive_rattachement_et_arret(self):
        self.enfant.stdout = io.BytesIO(b'{"type":"pret"}\n'+json.dumps(ordre()).encode()+b'\n')
        self.rattacher.side_effect = lambda _: self.enfant.stdin.write.assert_not_called()
        self.assertEqual(self.ecoute.connecter(self.ecoute.parametres()), "attente")
        args, kwargs = self.lancer.call_args
        self.assertEqual(args[0][0], "node-fictif")
        self.assertTrue(args[0][1].endswith("evenements_ha.js"))
        for secret in (CONFIG["jeton"], CODE, CONFIG["evenement"]):
            self.assertNotIn(secret, str(self.lancer.call_args))
        self.assertIs(kwargs["stderr"], ha.subprocess.DEVNULL)
        self.rattacher.assert_called_once_with(self.enfant)
        self.enfant.terminate.assert_called_once()
        self.enfant.stdin.close.assert_called_once()
        self.assertEqual(json.loads(self.enfant.stdin.write.call_args.args[0]),
                         dict({k: v for k, v in CONFIG.items() if k != "codes"}, decalage=0))
        self.executer.assert_called_once_with(self.profil, CODE)

    def test_dates_liste_blanche_et_rejeu_inter_connexions(self):
        date = int(time.time()*1000)
        self.recevoir(ordre(), {"type": "pret"}, ordre(code="e"*64), ordre(id=""), ordre(date=True),
                      ordre(date=date-12000), ordre(date=date+12000), ordre(date=date), ordre(date=date))
        self.recevoir({"type": "pret"}, ordre(date=date))
        self.executer.assert_called_once_with(self.profil, CODE)
        self.recevoir({"type": "pret"}, ordre(id="contexte-fictif-2"))
        self.assertEqual(self.executer.call_count, 2)

    def test_deux_scripts_distincts_dans_le_meme_contexte(self):
        autre = "f"*64
        vus = {}
        premier = ordre()
        second = dict(premier, code=autre)
        self.assertTrue(ha._accepter(premier, {CODE, autre}, vus))
        self.assertTrue(ha._accepter(second, {CODE, autre}, vus))
        self.assertFalse(ha._accepter(premier, {CODE, autre}, vus))

    def test_echec_commande_sans_nouvelle_tentative_ni_details_prives(self):
        self.executer.side_effect = Refus("Information confidentielle")
        meme = ordre()
        self.recevoir({"type": "pret"}, meme, meme, {"type": "vivant"})
        self.executer.assert_called_once()
        brut = self.ecoute.chemin.read_text(encoding="utf-8")
        self.assertEqual(json.loads(brut)["statut"], "refus")
        for secret in (CONFIG["jeton"], CODE, PROFIL["compte"], PROFIL["adresse"],
                       CONFIG["evenement"], "contexte-fictif", "confidentielle"):
            self.assertNotIn(secret, brut)
        self.assertTrue(ha.etat_ecoute(self.profil)["en_ligne"])
        self.assertFalse(ha.etat_ecoute(dict(self.profil, compte="autre"))["en_ligne"])
        with patch.object(ha.time, "time", return_value=time.time()+50):
            self.assertFalse(ha.etat_ecoute(self.profil)["en_ligne"])

    def test_aucun_ordre_sur_configuration_revoquee_ou_arret(self):
        cfg = self.ecoute.parametres()
        self.configuration.side_effect = [CONFIG, None]
        self.assertEqual(self.recevoir({"type": "pret"}, ordre(), config=cfg), "changement")
        self.configuration.side_effect = None
        self.profil["adresse"] = "192.168.10.11"
        self.configuration.return_value = dict(CONFIG, adresse=self.profil["adresse"])
        self.assertEqual(self.recevoir({"type": "pret"}, ordre(), config=cfg), "changement")
        self.ecoute.arret.touch()
        self.recevoir({"type": "pret"}, ordre())
        self.executer.assert_not_called()

    def test_delai_progressif_et_blocage_apres_refus_d_acces(self):
        self.ecoute.connecter = Mock(side_effect=[ErreurPC("indisponible"), "attente", "acces", "droits"])
        pauses = []
        def attendre(secondes):
            pauses.append(secondes)
            if len(pauses) == 4:
                self.configuration.return_value = dict(CONFIG, jeton="nouveau-fictif")
            if len(pauses) == 5:
                self.ecoute.fin.set()
        self.ecoute.fin.wait = attendre
        self.ecoute.boucle()
        self.assertEqual(pauses, [1, 2, 5, 5, 5])
        self.assertEqual(self.ecoute.connecter.call_count, 4)
        self.assertFalse(self.ecoute.chemin.exists())

    def test_changement_de_jeton_interrompt_le_delai_de_reconnexion(self):
        avant = self.ecoute.parametres()
        self.configuration.return_value = dict(CONFIG, jeton="autre-fictif")
        self.ecoute.pause = 60
        self.ecoute.fin.wait = Mock(return_value=False)
        self.ecoute.attendre(avant)
        self.ecoute.fin.wait.assert_called_once_with(2)

    def test_fiche_absente_sans_lancer_de_processus(self):
        consulte = threading.Event()
        def absent(profil):
            consulte.set()
            return None
        with ha.surveiller_ha(self.profil, self.ecoute.arret, self.rattacher, absent, self.executer):
            self.assertTrue(consulte.wait(2))
        self.lancer.assert_not_called()
        self.ma.verifier_serveur.assert_not_called()
        self.executer.assert_not_called()
