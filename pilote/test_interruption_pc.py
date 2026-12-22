"""Interactions et files fictives, sans compte, sans réseau ni lecteur physique."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import Mock, patch

import interruption_pc as audio
from connexion_pc import ErreurPC
from memoire_pc import _verrou
from pieces_pc import configurer_pieces, inventaire
from test_controle_pc import PC, morceau
from test_pieces_pc import ACTIF, AVEC_PC, DEUX, choix


AMAZON = "a" * 64
ECHO = "b" * 64
MICRO = "c" * 64
BUREAU = DEUX["player_id"]


class Interruption(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        self.etat = self.dossier / audio._ETAT
        self.enterContext(patch.object(audio, "dossier_pc", return_value=self.dossier))
        self.enterContext(patch("memoire_pc.dossier_pc", return_value=self.dossier))
        (self.dossier / "lecteur.dpapi").touch()
        if os.name != "nt":
            self.enterContext(patch.object(audio, "_dpapi", side_effect=lambda d, _: d[::-1]))
        self.temps = self.enterContext(patch.object(audio, "time", wraps=time))
        self.temps.monotonic.return_value = 100
        self.temps.time.return_value = 10000
        self.commandes = []
        self.compte = "compte-ma-fictif"
        self.lecteurs = {p["player_id"]: dict(deepcopy(p), playback_state="playing",
                        volume_muted=False, volume_control="native") for p in (ACTIF, DEUX)}
        self.lecteurs[BUREAU]["volume_level"] = 8
        self.files = {i: dict(queue_id=i, active=True, state="playing", items=2, current_index=0,
                           elapsed_time=30, current_item=dict(queue_id=i, queue_item_id="item-fictif",
                           media_item=morceau())) for i in self.lecteurs}
        self.lecture = self.enterContext(patch.object(audio, "MusicAssistant")).return_value
        self.lecture.fin = 1000
        self.lecture.side_effect = self.api
        self.sortie = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.statut = self.enterContext(patch.object(audio, "verifier_sortie",
            side_effect=lambda _: dict(player_volume=str(self.lecteurs[PC]["volume_level"]), player_muted="0")))
        self.apres = lambda: None
        self.confirmation = True
        profil = dict(deepcopy(AVEC_PC), compte="alexa-fictif", skill="skill-fictive",
                      adresse="192.168.10.8", jeton="jeton-fictif", acces_ma={"compte": self.compte})
        cle = inventaire(self.lecture, profil)["enceintes"][1]["cle"]
        self.profil = configurer_pieces(self.lecture, profil, [choix("pc"), choix(cle, 10, "Bureau")])
        self.actuel = self.enterContext(patch("memoire_pc.charger_profil", side_effect=lambda: self.profil))
        self.options = dict(mode="pause", delai=2, reduction=60, duree=5,
                            reprise=True, zones=["Salon", "Bureau"])
        self.dialogue = self.enterContext(patch.object(audio, "contexte_dialogue",
            side_effect=lambda p, e: (self.options, None)))
        self.lecture.reset_mock()

    def api(self, action, **args):
        if action == "players/all":
            return list(self.lecteurs.values())
        if action == "auth/me":
            return dict(user_id=self.compte)
        if action == "player_queues/get":
            return deepcopy(self.files[args["queue_id"]])
        if action == "players/get":
            self.apres()
            return deepcopy(self.lecteurs[args["player_id"]])
        lecteur = args.get("queue_id", args.get("player_id"))
        valeur = args.get("volume_level", action.rsplit("/", 1)[-1])
        self.commandes.append((lecteur, valeur))
        if self.confirmation:
            if type(valeur) is int:
                self.lecteurs[lecteur]["volume_level"] = valeur
            else:
                self.lecteurs[lecteur]["playback_state"] = self.files[lecteur]["state"] = (
                    "paused" if valeur == "pause" else "playing")

    def surveiller(self):
        self.assertTrue(self.enterContext(_verrou(self.dossier / audio._GARDE, 0)))

    def ouvrir(self, session=AMAZON, zones=("Salon",), local=False):
        return audio.ouvrir(self.profil, session, list(zones), self.options, local)

    def avancer(self, secondes=0):
        self.temps.monotonic.return_value += secondes
        self.temps.time.return_value += secondes
        audio._pas(self.profil, self.dossier)

    def test_inactif_ou_parametres_invalides_aucune_interruption(self):
        self.assertFalse(self.ouvrir())
        self.assertFalse(self.etat.exists())
        self.surveiller()
        for mauvais in (dict(mode="aucun"), dict(mode="inconnu"), dict(delai=-1),
                        dict(delai=True), dict(delai=11), dict(reprise=1), dict(reduction=19),
                        dict(reduction=101), dict(duree=21)):
            self.assertFalse(audio.ouvrir(self.profil, AMAZON, ["Salon"], dict(self.options, **mauvais), True))
        self.assertFalse(self.ouvrir("invalide"))
        self.assertFalse(self.ouvrir(zones=["Inconnue"]))
        self.assertFalse(self.etat.exists())
        self.lecture.assert_not_called()

    def test_pause_meme_piste_et_delai_sans_identifiants_clairs(self):
        self.surveiller()
        self.assertTrue(self.ouvrir())
        self.avancer()
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.assertTrue(audio.terminer(self.profil, AMAZON))
        for mot in (AMAZON.encode(), b"item-fictif", b"Salon", b"compte-ma-fictif"):
            self.assertNotIn(mot, self.etat.read_bytes())
        self.avancer(1)
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.avancer(1)
        self.assertEqual(self.commandes, [(PC, "pause"), (PC, "play")])
        self.assertFalse(self.etat.exists())
        self.avancer(3)
        self.assertEqual(len(self.commandes), 2)

    def test_pause_volontaire_prioritaire_meme_si_verrou_occupe(self):
        self.surveiller()
        self.assertTrue(self.ouvrir(zones=("Salon", "Bureau")))
        self.avancer()
        self.assertTrue(audio.terminer(self.profil, AMAZON))
        with _verrou(self.dossier / "interruption.lock", 0) as libre:
            self.assertTrue(libre)
            self.assertTrue(audio.annuler(self.profil, ["Salon"], "Pause"))
            self.api("player_queues/pause", queue_id=PC)
        self.avancer(2)
        self.assertNotIn((PC, "play"), self.commandes)
        self.assertIn((BUREAU, "play"), self.commandes)
        self.assertFalse(list(self.dossier.glob("priorite-*.stop")))

    def test_plusieurs_sessions_et_releve_du_micro(self):
        self.surveiller()
        self.ouvrir(MICRO, local=True)
        self.avancer()
        self.ouvrir(AMAZON)
        self.ouvrir(ECHO, zones=["Salon", "Bureau"])
        self.avancer(1)
        self.assertEqual(self.commandes, [(PC, "pause"), (BUREAU, "pause")])
        audio.terminer(self.profil, ECHO)
        self.avancer(2)
        self.assertEqual(self.commandes[-1], (BUREAU, "play"))
        audio.terminer(self.profil, AMAZON)
        self.avancer(2)
        self.assertEqual(self.commandes[-1], (PC, "play"))
        self.assertEqual(len(self.commandes), 4)

    def test_fin_de_session_perdue_et_prolongation(self):
        self.surveiller()
        self.ouvrir()
        self.avancer()
        self.avancer(12)
        self.assertTrue(audio.prolonger(self.profil, AMAZON))
        self.avancer(12)
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.avancer(8)
        self.assertEqual(self.commandes[-1], (PC, "play"))

    def test_nouvelle_interaction_sur_une_piece_liberee_separement(self):
        self.surveiller()
        self.ouvrir(AMAZON, zones=["Salon", "Bureau"])
        self.avancer()
        self.ouvrir(ECHO, zones=["Salon"])
        audio.terminer(self.profil, AMAZON)
        self.avancer(2)
        self.assertEqual(self.commandes[-1], (BUREAU, "play"))
        self.assertTrue(self.ouvrir(MICRO, zones=["Bureau"], local=True))
        self.avancer()
        self.assertEqual(self.commandes[-1], (BUREAU, "pause"))
        self.assertNotIn((PC, "play"), self.commandes)

    def test_interaction_locale_seule_et_reprise_desactivee(self):
        self.surveiller()
        self.ouvrir(MICRO, local=True)
        self.avancer()
        self.avancer(6)
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.avancer(1)
        self.assertEqual(self.commandes[-1], (PC, "play"))
        self.options["reprise"] = False
        self.ouvrir()
        self.avancer()
        audio.terminer(self.profil, AMAZON)
        self.avancer(2)
        self.assertEqual(self.commandes[-1], (PC, "pause"))
        self.assertFalse(self.etat.exists())

    def test_ne_jamais_relancer_un_lecteur_deja_en_pause_ou_non_verifie(self):
        self.surveiller()
        for i, ecart in enumerate((dict(playback_state="paused"), dict(available=False),
                dict(volume_level=6), dict(volume_level=None), dict(volume_level=0), dict(volume_muted=True),
                dict(active_source=None), dict(active_group="autre"), dict(device_info={}))):
            with self.subTest(ecart=ecart):
                normal = self.lecteurs[PC]
                self.lecteurs[PC] = dict(normal, **ecart)
                self.ouvrir(f"{i:064x}")
                self.avancer()
                self.lecteurs[PC] = normal
                self.avancer(20)
                self.assertFalse(self.commandes)

    def test_annulation_par_pause_arret_volume_ou_autre_commande(self):
        self.surveiller()
        for i, action in enumerate(("Pause", "Arreter", "Volume", "Monter", "Baisser", "Muet", "Son",
                                     "Reprendre", "Titre", "Suivant", "Precedent", "Transferer")):
            with self.subTest(action=action):
                self.lecteurs[PC]["playback_state"] = self.files[PC]["state"] = "playing"
                session = f"{i:064x}"
                self.assertTrue(self.ouvrir(session))
                self.avancer()
                self.assertFalse(audio.annuler(self.profil, ["Salon"], "Info"))
                self.assertTrue(audio.annuler(self.profil, ["Salon"], action))
                self.assertTrue(audio.prolonger(self.profil, session))
                self.avancer(20)
                self.assertEqual(self.commandes, [(PC, "pause")] * (i + 1))

    def test_reprise_bloquee_si_etat_volume_titre_file_ou_compte_modifies(self):
        self.surveiller()
        def ecarts():
            return [(self.lecteurs[PC], "volume_level", 2),
                    (self.lecteurs[PC], "active_group", "groupe"),
                    (self.lecteurs[PC], "available", False),
                    (self.lecteurs[PC], "active_source", "autre"),
                    (self.files[PC], "items", 8),
                    (self.files[PC], "elapsed_time", 42),
                    (self.files[PC]["current_item"], "queue_item_id", "autre"),
                    (self.files[PC]["current_item"], "media_item", morceau(source="qobuz--autre")),
                    (self.options, "mode", "aucun"),
                    (self.profil["pieces"]["Salon"], "plafond", 4),
                    (self.profil["natif"], "sortie", "autre"),
                    (self.profil["acces_ma"], "compte", "autre")]
        for i, (objet, cle, autre) in enumerate(ecarts()):
            with self.subTest(cle=cle):
                self.lecteurs[PC]["playback_state"] = self.files[PC]["state"] = "playing"
                session = f"{i:064x}"
                self.ouvrir(session)
                self.avancer()
                self.avancer(0.2)
                avant = objet.get(cle)
                objet[cle] = autre
                audio.terminer(self.profil, session)
                self.avancer(2)
                self.assertEqual(self.commandes, [(PC, "pause")] * (i + 1))
                objet[cle] = avant

    def test_attenuation_progressive_et_restauration_exacte(self):
        self.surveiller()
        self.options.update(mode="attenuation", reduction=75)
        self.ouvrir(zones=["Bureau"])
        for _ in range(8):
            self.avancer(0.1)
        descente = [v for i, v in self.commandes]
        self.assertEqual(descente, sorted(set(descente), reverse=True))
        self.assertEqual(descente[-1], 2)
        self.assertGreater(len(descente), 1)
        audio.terminer(self.profil, AMAZON)
        self.avancer(2)
        for _ in range(8):
            self.avancer(0.1)
        retour = [v for i, v in self.commandes][len(descente):]
        self.assertEqual(retour, sorted(set(retour)))
        self.assertEqual(retour[-1], 8)
        self.assertNotIn("play", retour)

    def test_ne_pas_corriger_un_changement_manuel_de_volume(self):
        self.surveiller()
        self.options.update(mode="attenuation", reduction=100)
        self.ouvrir()
        self.avancer()
        self.lecteurs[PC]["volume_level"] = 1
        self.avancer(0.2)
        self.avancer(20)
        self.assertEqual(self.commandes, [(PC, 2)])

    def test_changement_de_titre_retablit_le_volume_avant_la_commande(self):
        self.surveiller()
        self.options.update(mode="attenuation", reduction=100)
        self.ouvrir()
        self.avancer()
        audio.annuler(self.profil, ["Salon"], "Titre")
        self.assertEqual(self.commandes, [(PC, 2), (PC, 4)])
        self.avancer(20)
        self.assertEqual(len(self.commandes), 2)

    def test_pas_de_reprise_tardive_meme_si_le_relais_sort_de_veille(self):
        self.surveiller()
        self.ouvrir()
        self.avancer()
        self.avancer(31)
        self.assertEqual(self.commandes, [(PC, "pause")])

    def test_minuterie_echue_pendant_la_pause(self):
        self.surveiller()
        with patch.object(audio, "lire_memoire", return_value={"arrets": {"Salon": {"fin": 10004}}}):
            self.ouvrir()
            self.avancer()
            self.avancer(20)
            self.assertEqual(self.commandes, [(PC, "pause")])

    def test_annulation_pendant_le_controle_et_pas_de_deuxieme_ecriture(self):
        self.surveiller()
        self.ouvrir()
        self.avancer()
        self.apres = lambda: audio.annuler(self.profil, ["Salon"], "Pause")
        self.avancer(20)
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.apres = lambda: None
        self.lecteurs[PC]["playback_state"] = self.files[PC]["state"] = "playing"
        self.ouvrir()
        self.confirmation = False
        self.avancer()
        self.avancer(20)
        self.assertEqual(self.commandes, [(PC, "pause")] * 2)

    def test_verrou_des_sessions_et_redemarrage_sans_reprise(self):
        self.surveiller()
        with ThreadPoolExecutor(max_workers=2) as pool:
            travaux = [pool.submit(self.ouvrir, s) for s in (AMAZON, ECHO)]
            self.assertTrue(all(f.result() for f in travaux))
        self.avancer()
        self.assertEqual(self.commandes, [(PC, "pause")])
        audio.terminer(self.profil, AMAZON)
        self.avancer(2)
        self.assertEqual(self.commandes, [(PC, "pause")])
        self.assertFalse(audio.ouvrir(dict(self.profil, compte="autre"), ECHO, ["Salon"], self.options))
        self.lecture.verifier_serveur.side_effect = ErreurPC("Indisponible")
        self.avancer(18)
        self.assertEqual(len(self.commandes), 1)

    def test_superviseur_reel_et_suppression_au_redemarrage(self):
        arrivee = threading.Event()
        arret = self.dossier / "arreter"
        def observer(action, **args):
            resultat = self.api(action, **args)
            if action == "player_queues/pause":
                arrivee.set()
            return resultat
        self.lecture.side_effect = observer
        with audio.surveiller_interruptions(self.profil, arret):
            self.assertTrue(self.ouvrir())
            self.assertTrue(arrivee.wait(3))
        self.assertFalse(self.etat.exists())
        self.etat.write_bytes(b"ancien-etat-illisible")
        with audio.surveiller_interruptions(self.profil, arret):
            self.assertFalse(self.etat.exists())
            self.assertFalse(audio.terminer(self.profil, AMAZON))
        self.assertEqual(self.commandes, [(PC, "pause")])
