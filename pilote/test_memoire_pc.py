"""Mémoire et arrêts programmés avec deux lecteurs fictifs et une horloge contrôlée."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

import memoire_pc as mem
from connexion_pc import ErreurPC
from lambda_function import Refus
from pieces_pc import configurer_pieces, inventaire
from test_controle_pc import morceau
from test_pieces_pc import ACTIF, AVEC_PC, DEUX, choix


class Memoire(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(mem, "dossier_pc", return_value=self.dossier))
        (self.dossier / "lecteur.dpapi").touch()
        if os.name != "nt":
            # Le stockage DPAPI réel est testé sur Windows.
            self.enterContext(patch.object(mem, "_dpapi", side_effect=lambda data, _: data[::-1]))
        self.horloge = self.enterContext(patch.object(mem, "time", wraps=time))
        self.horloge.time.return_value = 10_000
        self.sortie = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.service = self.enterContext(patch.object(mem, "MusicAssistant")).return_value
        self.service.side_effect = self.api
        self.joueurs = {p["player_id"]: dict(p, playback_state="playing") for p in (ACTIF, DEUX)}
        self.titre = morceau()
        pc = dict(deepcopy(AVEC_PC), compte="compte-fictif", skill="skill-fictive",
                  adresse="192.168.10.8", jeton="jeton-fictif")
        enceinte = inventaire(self.service, pc)["enceintes"][1]
        self.profil = configurer_pieces(self.service, pc, [choix("pc"), choix(enceinte["cle"], 8, "Bureau")])
        self.actuel = self.enterContext(patch.object(mem, "charger_profil", side_effect=lambda: self.profil))
        self.commandes = []
        self.apres_verification = lambda: None
        self.service.reset_mock()

    def surveiller(self):
        self.assertTrue(self.enterContext(mem._verrou(self.dossier / "minuteries.lock", 0)))

    def api(self, action, **args):
        if action == "players/all":
            return list(self.joueurs.values())
        if action == "players/get":
            self.apres_verification()
            return self.joueurs[args["player_id"]]
        if action == "player_queues/get":
            q = args["queue_id"]
            return dict(queue_id=q, current_item=dict(queue_id=q, media_item=self.titre))
        self.commandes.append((action, args))

    def avancer(self, secondes):
        self.horloge.time.return_value += secondes
        mem.verifier_minuteries(self.profil)

    def test_derniere_piece_liee_a_la_sortie_et_au_foyer(self):
        self.assertIsNone(mem.derniere_piece(self.profil))
        self.assertTrue(mem.memoriser(self.profil, "Salon"))
        self.assertEqual(mem.derniere_piece(deepcopy(self.profil)), "Salon")
        for cle in ("skill", "serveur", "compte", "qobuz"):
            autre = dict(self.profil, **{cle: "autre"})
            self.assertIsNone(mem.derniere_piece(autre))
            self.assertFalse(mem.memoriser(autre, "Bureau"))
        self.assertEqual(mem.derniere_piece(self.profil), "Salon")
        self.assertFalse(mem.memoriser(self.profil, "Inconnue"))
        self.profil["natif"]["sortie"] = "autre-sortie"
        self.assertIsNone(mem.derniere_piece(self.profil))
        self.assertTrue(mem.memoriser(self.profil, "Bureau"))
        self.profil["pieces"]["Bureau"]["cle"] = "b" * 64
        self.assertIsNone(mem.derniere_piece(self.profil))
        self.assertFalse(self.commandes)

    def test_profil_absent_ou_erreur_de_sauvegarde_sans_effet_secondaire(self):
        (self.dossier / "lecteur.dpapi").unlink()
        self.assertFalse(mem.memoriser(self.profil, "Bureau"))
        self.assertFalse(list(self.dossier.iterdir()))
        (self.dossier / "lecteur.dpapi").touch()
        with patch.object(mem, "_dpapi", side_effect=ErreurPC("Erreur DPAPI")):
            self.assertFalse(mem.memoriser(self.profil, "Salon"))
        self.assertFalse((self.dossier / "memoire.dpapi").exists())
        self.assertFalse(list(self.dossier.glob("*.part")))

    def test_refus_sans_supervision_et_durees_bornees(self):
        with self.assertRaises(Refus):
            mem.programmer(self.profil, "Salon", 2)
        self.surveiller()
        for minutes in (-1, 0, False, True, 181, 3.5, "12", None):
            with self.assertRaises(Refus):
                mem.programmer(self.profil, "Salon", minutes)
        self.service.assert_not_called()
        mem.programmer(self.profil, "Salon", 180)
        self.assertEqual(mem.minuteries(self.profil), {"Salon": 180})
        mem.programmer(self.profil, "Salon", 1)
        self.assertEqual(mem.minuteries(self.profil), {"Salon": 1})
        self.assertIn("annulée", mem.annuler(self.profil, "Salon"))
        self.assertIn("Aucune", mem.annuler(self.profil, "Salon"))
        self.avancer(60)
        self.assertFalse(self.commandes)

    def test_arrets_independants_sans_donnees_claires_et_sans_repetition(self):
        self.surveiller()
        with ThreadPoolExecutor(max_workers=3) as pool:
            travaux = [pool.submit(mem.programmer, self.profil, z, t) for z, t in (("Bureau", 2), ("Salon", 1))]
            travaux.append(pool.submit(mem.memoriser, self.profil, "Salon"))
            self.assertTrue(all(f.result() for f in travaux))
        self.assertEqual(mem.minuteries(self.profil), {"Salon": 1, "Bureau": 2})
        self.assertEqual(mem.derniere_piece(self.profil), "Salon")
        donnees = (self.dossier / "memoire.dpapi").read_bytes()
        for mot in (b"Bureau", b"Salon", b"compte-fictif", b"jeton-fictif"):
            self.assertNotIn(mot, donnees)
        self.service.reset_mock()
        self.avancer(59)
        self.service.assert_not_called()
        self.avancer(1)
        self.assertEqual(self.commandes, [("player_queues/stop", {"queue_id": ACTIF["player_id"]})])
        self.assertEqual(mem.minuteries(self.profil), {"Bureau": 1})
        self.avancer(60)
        self.avancer(1)
        self.assertEqual(len(self.commandes), 2)
        self.assertEqual(self.commandes[1], ("player_queues/stop", {"queue_id": DEUX["player_id"]}))
        self.assertFalse(mem.minuteries(self.profil))

    def test_annulation_ou_remplacement_pendant_les_lectures_reseau(self):
        self.surveiller()
        mem.programmer(self.profil, "Bureau", 1)
        self.apres_verification = lambda: mem.annuler(self.profil, "Bureau")
        self.avancer(60)
        self.assertFalse(self.commandes)
        self.apres_verification = lambda: None
        mem.programmer(self.profil, "Bureau", 1)
        def reprogrammer():
            self.apres_verification = lambda: None
            mem.programmer(self.profil, "Bureau", 2)
        self.apres_verification = reprogrammer
        self.avancer(60)
        self.assertFalse(self.commandes)
        self.assertEqual(mem.minuteries(self.profil), {"Bureau": 2})

    def test_source_disparue_et_groupe_interdisent_l_arret(self):
        self.surveiller()
        lecteur = DEUX["player_id"]
        for ecart in (dict(active_source="autre"), dict(active_source=None), dict(active_group="autre"),
                      dict(playback_state="paused"), dict(available=False), dict(device_info={}),
                      dict(group_members=[lecteur, "autre"])):
            self.joueurs[lecteur] = dict(DEUX, playback_state="playing")
            mem.programmer(self.profil, "Bureau", 1)
            self.joueurs[lecteur].update(ecart)
            self.avancer(60)
        mem.programmer(self.profil, "Salon", 1)
        self.titre = morceau(source="qobuz--autre")
        self.avancer(60)
        self.titre = morceau()
        self.avancer(5)
        self.assertFalse(self.commandes)

    def test_lecteur_modifie_ou_minuterie_perimee_ne_sont_pas_contactes(self):
        self.surveiller()
        mem.programmer(self.profil, "Salon", 1)
        mem.programmer(self.profil, "Bureau", 2)
        self.profil["natif"]["sortie"] = "autre"
        self.service.reset_mock()
        self.avancer(60)
        self.avancer(130)
        self.service.assert_not_called()
        self.assertFalse(self.commandes)
        self.assertFalse(mem.minuteries(self.profil))

    def test_reprise_apres_coupure_breve_sans_rejouer_un_arret_incertain(self):
        self.surveiller()
        mem.programmer(self.profil, "Salon", 1)
        self.service.verifier_serveur.side_effect = ErreurPC("Indisponible")
        self.avancer(60)
        self.assertFalse(self.commandes)
        self.service.verifier_serveur.side_effect = None
        def panne(action, **args):
            retour = self.api(action, **args)
            if action == "player_queues/stop":
                raise ErreurPC("Réponse perdue")
            return retour
        self.service.side_effect = panne
        self.avancer(5)
        self.avancer(5)
        self.assertEqual(self.commandes, [("player_queues/stop", {"queue_id": ACTIF["player_id"]})])

    def test_autre_profil_ne_declenche_pas_la_minuterie(self):
        self.surveiller()
        mem.programmer(self.profil, "Salon", 1)
        self.service.reset_mock()
        self.horloge.time.return_value += 60
        mem.verifier_minuteries(dict(self.profil, compte="autre"))
        self.service.assert_not_called()
        self.assertFalse(self.commandes)

    def test_fil_du_relais_reagit_a_une_nouvelle_minuterie_entre_deux_commandes(self):
        arret = self.dossier / "arreter"
        attente, envoi = threading.Event(), threading.Event()
        def observer(action, **args):
            retour = self.api(action, **args)
            if action == "player_queues/stop":
                envoi.set()
            return retour
        self.service.side_effect = observer
        verifier = mem.verifier_minuteries
        def faire_le_point(profil, interrompu):
            prochain = verifier(profil, interrompu)
            attente.set()
            return prochain
        with patch.object(mem, "_INTERVALLE", 0.02), patch.object(
                mem, "verifier_minuteries", side_effect=faire_le_point), mem.surveiller_minuteries(self.profil, arret):
            self.assertTrue(mem.memoriser(self.profil, "Salon"))
            self.assertTrue(attente.wait(2))
            mem.programmer(self.profil, "Bureau", 2)
            self.horloge.time.return_value += 120
            self.assertTrue(envoi.wait(2))
        self.assertFalse(mem._surveillance_active())
        self.assertEqual(self.commandes, [("player_queues/stop", {"queue_id": DEUX["player_id"]})])
