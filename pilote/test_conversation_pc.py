"""Connexion du bureau, de l’Echo et du dialogue sur un foyer entièrement fictif."""
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import unittest
from unittest.mock import Mock, patch

import alexa_pc as pc
import bureau
import commandes_pc
import console_pc
import dialogue_pc
import interruption_pc
from test_bureau import PROFIL
from test_dialogue_pc import ECHO, REGLAGES
from test_groupes_pc import ZONES, profil_groupe
from test_pieces_pc import UN, DEUX


class Conversation(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        (self.dossier / "lecteur.dpapi").touch()
        self.profil = profil_groupe(dict(deepcopy(PROFIL), compte="a"*64))
        self.profil.update(zones_alexa=ZONES.copy(), modele_alexa=dict(
            serveur=PROFIL["serveur"], skill=PROFIL["skill"], version="1.3", empreinte="modele-fictif"))
        for module in (pc, bureau, console_pc, dialogue_pc, interruption_pc):
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.dossier))
        for module in (pc, bureau, dialogue_pc):
            self.enterContext(patch.object(module, "charger_profil", side_effect=lambda: self.profil))
        if os.name != "nt":
            self.enterContext(patch.object(dialogue_pc, "_dpapi", side_effect=lambda d, _: d[::-1]))
        self.enterContext(patch.object(bureau, "verrou", side_effect=lambda **_: nullcontext(True)))
        self.enterContext(patch.object(bureau, "relais_actif", return_value=True))
        self.enterContext(patch.object(bureau, "enregistrer_profil", side_effect=self.profil.update))
        self.api = self.enterContext(patch.object(pc, "MusicAssistant")).return_value
        self.ouvrir = self.enterContext(patch.object(pc, "ouvrir"))
        self.fin = self.enterContext(patch.object(pc, "terminer"))
        self.prolonger = self.enterContext(patch.object(pc, "prolonger"))
        self.priorite = self.enterContext(patch.object(commandes_pc, "priorite_utilisateur"))
        self.enterContext(patch.object(commandes_pc, "memoriser"))
        self.enterContext(patch.object(commandes_pc, "derniere_piece", return_value="Séjour"))
        self.session = "d"*64

    def envoyer(self, genre="LaunchRequest", nom="", slots=None, **options):
        requete = dict(type=genre, skill=PROFIL["skill"], compte=self.profil["compte"],
                       session=self.session, appareil=ECHO, intent=dict(name=nom, slots=slots or {}))
        requete.update(options)
        return pc.traiter(requete)["response"]

    def regler(self, **options):
        resultat = bureau.executer(dict(dict(REGLAGES, action="conversation"), **options))
        self.assertTrue(resultat["ok"])
        return resultat["conversation"]

    def dire(self, nom, **slots):
        return self.envoyer("IntentRequest", nom, {k: {"value": v} for k, v in slots.items()})

    def test_piece_seule_puis_une_seule_commande_musicale(self):
        self.profil["piece_explicite"] = True
        self.regler(enchainer=True, mode="aucun")
        with patch.object(commandes_pc, "executer_voix", return_value="Lecture demandée.") as ordre:
            for texte, action, valeur in (("La Bohème", "Musique", "La Bohème"),
                                          ("joue le titre Nuages", "Titre", "Nuages"),
                                          ("l’artiste Daft Punk", "Artiste", "Daft Punk"),
                                          ("album Horizons", "Album", "Horizons"),
                                          ("ma playlist Jazz", "Playlist", "Jazz")):
                with self.subTest(texte=texte):
                    ordre.reset_mock()
                    self.api.reset_mock()
                    question = self.dire("ChoisirPiece", zone="séjour")
                    self.assertFalse(question["shouldEndSession"])
                    self.assertIn("Séjour", question["outputSpeech"]["text"])
                    self.assertEqual(question["directives"][0]["type"], "Dialog.ElicitSlot")
                    self.assertEqual(question["directives"][0]["updatedIntent"]["name"], "MusiqueIci")
                    self.assertNotIn("Get Lucky", str(question))
                    self.api.verifier_serveur.assert_not_called()
                    ordre.assert_not_called()
                    self.dire("MusiqueIci", recherche=texte)
                    self.assertEqual(ordre.call_args.args[2], dict(action=action, valeur=valeur,
                                                                 zone="Séjour", destination=None))
                    self.assertIn("Précisez", self.dire("PauseIci")["outputSpeech"]["text"])
                    self.assertEqual(ordre.call_count, 1)

    def test_changement_de_piece_et_precisions_sans_ordre_vide(self):
        self.profil["piece_explicite"] = True
        self.regler(enchainer=True, mode="aucun")
        with patch.object(commandes_pc, "executer_voix", return_value="Demande reçue.") as ordre:
            self.dire("MusiqueIci", recherche="au séjour")
            self.dire("MusiqueIci", recherche="Terrasse")
            self.dire("AMAZON.FallbackIntent")
            question = self.dire("MusiqueIci", recherche="l'artiste")
            self.assertIn("Terrasse. Quel artiste", question["outputSpeech"]["text"])
            self.dire("MusiqueIci")
            self.api.verifier_serveur.assert_not_called()
            ordre.assert_not_called()
            self.dire("MusiqueIci", recherche="Daft Punk")
            self.assertEqual(ordre.call_args.args[2], dict(action="Artiste", valeur="Daft Punk",
                                                         zone="Terrasse", destination=None))
            self.dire("ChoisirPiece", zone="terrasse")
            self.dire("ArreterPiece", zone="séjour")
            self.assertEqual(ordre.call_args.args[2]["zone"], "Séjour")

    def test_annulation_et_fin_de_session_oublient_le_choix(self):
        self.profil["piece_explicite"] = True
        self.regler(enchainer=True, mode="aucun")
        for evenement in ("SessionEndedRequest", "LaunchRequest", "AMAZON.StopIntent",
                          "AMAZON.CancelIntent", "annule"):
            self.dire("ChoisirPiece", zone="terrasse")
            if evenement.endswith("Request"):
                self.envoyer(evenement)
            elif evenement == "annule":
                self.dire("MusiqueIci", recherche=evenement)
            else:
                self.dire(evenement)
            self.assertIn("Précisez", self.dire("TitreIci", recherche="Nuages")["outputSpeech"]["text"])
        self.api.verifier_serveur.assert_not_called()
        self.priorite.assert_not_called()

    def test_piece_seule_puis_pause_sans_lecture_parasite(self):
        self.regler(enchainer=False)
        self.profil["piece_explicite"] = True
        self.assertFalse(self.dire("ChoisirPiece", zone="terrasse")["shouldEndSession"])
        self.api.side_effect = [DEUX, None]
        reponse = self.dire("MusiqueIci", recherche="pause")
        self.assertTrue(reponse["shouldEndSession"])
        self.assertEqual(self.api.call_args.args, ("player_queues/pause",))
        self.assertEqual(self.api.call_args.kwargs["queue_id"], DEUX["player_id"])

    def test_sonde_ou_utilisateur_invalide_sans_interruption_ni_enrolement(self):
        self.regler(mode="pause")
        bureau.executer(dict(action="detecter_echo"))
        with patch.object(console_pc, "_simuler_ouverture", side_effect=RuntimeError("test")):
            with self.assertRaises(RuntimeError):
                console_pc.verifier_routage(self.profil)
        self.assertFalse(console_pc.sonde_en_cours())
        (self.dossier / "sonde-test.active").touch()
        self.envoyer()
        (self.dossier / "sonde-test.active").unlink()
        self.envoyer(compte="0"*64)
        self.envoyer(session=None)
        self.envoyer(skill="autre")
        self.envoyer("SessionEndedRequest", compte="0"*64)
        self.ouvrir.assert_not_called()
        self.fin.assert_not_called()
        self.assertFalse(dialogue_pc.etat_dialogue(self.profil)["candidat_echo"])

    def test_session_authentifiee_active_et_fin_sans_reponse(self):
        self.regler(mode="pause")
        accueil = self.envoyer()
        self.assertFalse(accueil["shouldEndSession"])
        self.assertNotIn("reprompt", accueil)
        self.ouvrir.assert_called_once_with(self.profil, self.session, ZONES, dict(REGLAGES, mode="pause"))
        self.api.side_effect = [UN, None]
        self.assertFalse(self.envoyer("IntentRequest", "PauseIci")["shouldEndSession"])
        self.priorite.assert_called_once_with(self.profil, ["Séjour"], "Pause")
        self.prolonger.assert_called_once_with(self.profil, self.session)
        self.fin.assert_not_called()
        self.assertEqual(self.envoyer("SessionEndedRequest"), {})
        self.fin.assert_called_once_with(self.profil, self.session)

    def test_fermeture_explicite_et_mode_classique(self):
        self.regler(enchainer=False)
        self.envoyer()
        self.api.side_effect = [UN, None]
        self.assertTrue(self.envoyer("IntentRequest", "PauseIci")["shouldEndSession"])
        self.fin.assert_called_once_with(self.profil, self.session)
        self.regler(enchainer=True)
        self.assertTrue(self.envoyer("IntentRequest", "AMAZON.StopIntent")["shouldEndSession"])
        self.assertEqual(self.fin.call_count, 2)

    def test_echo_associe_prioritaire_sur_memoire_uniquement_sans_lieu(self):
        self.regler()
        bureau.executer(dict(action="detecter_echo"))
        self.assertTrue(self.envoyer()["shouldEndSession"])
        self.ouvrir.assert_not_called()
        cle = dialogue_pc.etat_dialogue(self.profil)["candidat_echo"]
        resultat = bureau.executer(dict(action="associer_echo", cle=cle, zone="Terrasse", nom="Enceinte test"))
        self.assertNotIn(ECHO, json.dumps(resultat))
        self.envoyer()
        self.assertEqual(self.ouvrir.call_args.args[2], ["Terrasse"])
        self.api.side_effect = [DEUX, None, UN, None]
        self.envoyer("IntentRequest", "PauseIci")
        self.assertEqual(self.api.call_args.kwargs["queue_id"], DEUX["player_id"])
        self.envoyer("IntentRequest", "ArreterPiece", {"zone":dict(value="séjour")})
        self.assertEqual(self.api.call_args.kwargs["queue_id"], UN["player_id"])
        del self.profil["pieces"]["Terrasse"]
        self.api.reset_mock()
        self.ouvrir.reset_mock()
        self.envoyer()
        self.envoyer("IntentRequest", "PauseIci")
        self.api.assert_not_called()
        self.ouvrir.assert_not_called()

    def test_reveil_local_sans_audio_et_uniquement_sur_la_piece_choisie(self):
        self.regler(zones=["Séjour"])
        with patch.object(bureau, "interrompre", return_value=True) as reveil:
            for zone, duree in (("Terrasse", 6), ("Séjour", 2), ("Séjour", 21), ("Séjour", True)):
                self.assertFalse(bureau.repondre(json.dumps(dict(action="reveil_local", zone=zone,
                                                                duree=duree)).encode())["ok"])
            reveil.assert_not_called()
            self.assertTrue(bureau.executer(dict(action="reveil_local", zone="Séjour", duree=8))["ok"])
            self.assertEqual(reveil.call_args.args[2], ["Séjour"])
            self.assertTrue(reveil.call_args.kwargs["local"])
            self.assertEqual(reveil.call_args.args[3]["duree"], 8)

    def test_sauvegarde_des_alias_et_retrait_si_piece_supprimee(self):
        entree = dict(phrase="pause café", action="Pause", zone="Terrasse", valeur="")
        retour = bureau.executer(dict(action="raccourcis", raccourcis=[entree]))
        self.assertTrue(retour["ok"])
        self.assertFalse(retour["raccourcis"][0]["actif"])
        self.profil["raccourcis_alexa"] = self.profil["raccourcis"].copy()
        with patch.object(bureau, "_service", return_value=Mock(return_value=[])):
            self.assertTrue(bureau.executer(dict(action="pieces", pieces=[]))["ok"])
        self.assertFalse(self.profil["raccourcis"] or self.profil["raccourcis_alexa"])
