"""Vérification du trajet décodage, profil, destination et commande sur des lecteurs fictifs."""
import json
import re
import unittest
from unittest.mock import Mock, call, patch

import alexa_pc
import bureau
import commandes_pc as cmd
from lambda_function import Refus
from modele_pieces import decoder, generer
from test_bureau import PROFIL, piste
from test_controle_pc import morceau
from test_groupes_pc import GID, IDS, ZONES, groupe, profil_groupe
from test_pieces_pc import UN, DEUX


class Commandes(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.profil = profil_groupe(dict(PROFIL, compte="a"*64))
        self.profil.update(zones_alexa=ZONES.copy(), modele_alexa=dict(
            serveur=PROFIL["serveur"], skill=PROFIL["skill"], version="1.3", empreinte="modele-fictif"))
        self.liste = [UN.copy(), DEUX.copy()]
        self.pistes = [dict(piste(1), name="Get Lucky")]
        self.ordres = []
        self.service = Mock(side_effect=self.ma)
        for module in (alexa_pc, bureau):
            self.enterContext(patch.object(module, "charger_profil", return_value=self.profil))
            self.enterContext(patch.object(module, "MusicAssistant", return_value=self.service))
        self.memoire = self.enterContext(patch.object(cmd, "memoriser"))
        self.dernier = self.enterContext(patch.object(cmd, "derniere_piece", return_value=None))

    def ma(self, action, **args):
        if action == "players/all":
            return self.liste.copy()
        if action == "players/get":
            return next(p for p in self.liste if p["player_id"] == args["player_id"])
        if action == "config/players/get_value":
            return {"group_members": IDS, "dynamic_members": False}[args["key"]]
        if action == "music/search":
            if args["media_types"] == ["artist"]:
                return {"artists": [dict(morceau("artist"), name="Daft Punk")]}
            return {"tracks": self.pistes}
        if action == "player_queues/get":
            return {"queue_id": args["queue_id"], "items": 0}
        self.ordres.append((action, args))

    def voix(self, nom, **valeurs):
        intention = dict(name=nom, slots={k: {"value": v} for k, v in valeurs.items()})
        demande = dict(skill=self.profil["skill"], compte=self.profil["compte"],
                       type="IntentRequest", intent=intention)
        return alexa_pc.traiter(demande)["response"]["outputSpeech"]["text"]

    def test_derniere_piece_uniquement_apres_succes_sur_cette_piece(self):
        self.voix("PauseIci")
        self.assertFalse(self.ordres)
        self.memoire.assert_not_called()
        self.voix("ArreterPiece", zone="terrasse")
        self.memoire.assert_called_once_with(self.profil, "Terrasse")
        self.dernier.return_value = "Terrasse"
        self.voix("PauseIci")
        self.assertEqual(self.ordres, [("player_queues/stop", {"queue_id": IDS[1]}),
                                      ("player_queues/pause", {"queue_id": IDS[1]})])
        self.profil["zones_alexa"] = ["Séjour"]
        self.voix("ArreterPiece", zone="terrasse")
        self.assertEqual(len(self.ordres), 2)
        self.voix("PauseIci")
        self.assertEqual(self.ordres[-1][1]["queue_id"], IDS[0])

    def test_volume_et_parametres_inconnus_bloques_avant_toute_ecriture(self):
        self.voix("VolumePiece", zone="séjour", niveau="5")
        self.voix("MonterPiece", zone="terrasse", lecteur="intrus")
        self.voix("RepeterFilePartout")
        self.voix("MuetPiece", zone="pièce inconnue")
        self.voix("VolumeIci", niveau="5")
        self.voix("VolumePiece", zone="terrasse", niveau="10")
        self.assertFalse(self.ordres)
        self.memoire.assert_not_called()
        self.voix("BaisserPiece", zone="séjour")
        self.assertEqual(self.ordres, [("players/cmd/volume_set", dict(player_id=IDS[0], volume_level=2))])

    def test_suppression_ne_redirige_pas_la_demande_vers_la_derniere_sortie(self):
        del self.profil["pieces"]["Terrasse"]
        self.voix("PausePartout")
        self.voix("PauseIci")
        self.voix("ArreterPiece", zone="terrasse")
        self.assertFalse(self.ordres)
        self.voix("ArreterPiece", zone="séjour")
        self.assertEqual(self.ordres, [("player_queues/stop", {"queue_id": IDS[0]})])

    def test_partout_groupe_ou_files_independantes_sans_aucun_repli_dangereux(self):
        self.voix("TitrePartout", recherche="get lucky")
        self.assertCountEqual([a["queue_id"] for _, a in self.ordres], IDS)
        self.liste.append(groupe())
        self.ordres.clear()
        self.voix("TitrePartout", recherche="get lucky")
        self.assertEqual([a["queue_id"] for _, a in self.ordres], [GID])
        self.liste[1]["volume_level"] = 10
        self.voix("TitrePartout", recherche="get lucky")
        self.assertEqual(len(self.ordres), 1)
        self.memoire.assert_not_called()

    def test_demande_libre_identifie_le_titre_ou_lartiste_dans_qobuz(self):
        self.voix("MusiqueIci", recherche="get lucky sur la terrasse")
        self.voix("MusiqueIci", recherche="daft punk au séjour")
        self.assertEqual([a["media"] for _, a in self.ordres], [self.pistes[0]["uri"], morceau("artist")["uri"]])
        self.assertEqual([a["queue_id"] for _, a in self.ordres], IDS[::-1])

    def test_transfert_et_minuterie_lies_au_nom_de_piece(self):
        with patch.object(cmd, "transferer", return_value="OK") as transfert:
            self.voix("TransfererPiece", zone="séjour", destination="terrasse")
            transfert.assert_called_once_with(self.service, self.profil, "Séjour", "Terrasse")
            self.memoire.assert_called_once_with(self.profil, "Terrasse")
        with patch.object(cmd, "programmer", return_value="OK") as minuterie:
            self.voix("MinuteriePiece", zone="terrasse", minutes="10")
            minuterie.assert_called_once_with(self.profil, "Terrasse", 10)
        with patch.object(cmd, "annuler", return_value="OK") as annulation, patch.object(
                bureau, "_service", side_effect=AssertionError("L’annulation doit être locale")):
            self.assertTrue(bureau.executer(dict(action="option", zone="Séjour", operation="AnnulerMinuterie"))["ok"])
            annulation.assert_called_once_with(self.profil, "Séjour")

    def test_ajout_depuis_les_resultats_et_refus_si_cle_absente(self):
        requete = dict(action="option", zone="Séjour", operation="Ajouter", valeur="get lucky")
        self.assertFalse(bureau.repondre(json.dumps(requete).encode())["ok"])
        resultat = bureau.executer(dict(action="rechercher", intention="TitreSalon", zones=["Séjour"],
                                        valeur="get lucky"))["resultats"][0]
        self.assertTrue(bureau.executer(dict(requete, cle=resultat["cle"]))["ok"])
        self.assertEqual(self.ordres, [("player_queues/play_media", dict(
            queue_id=IDS[0], media=self.pistes[0]["uri"], option="add"))])

    def test_identite_de_la_skill_et_champs_compilables(self):
        self.assertTrue(cmd.modele_actuel(self.profil))
        self.profil["modele_alexa"]["serveur"] = "autre-foyer"
        self.assertFalse(cmd.modele_actuel(self.profil))
        self.voix("ArreterPiece", zone="terrasse")
        self.assertFalse(self.ordres)
        for zones in (["Salon"], ["Entrée", "Atelier", "Chambre 2", "Bureau"]):
            for i in generer(zones)["interactionModel"]["languageModel"]["intents"]:
                for phrase in i.get("samples", []):
                    self.assertIsNone(re.search(r"\S\{|\}\S", phrase), phrase)
        with self.assertRaises(Refus):
            decoder({"name": "TransfererIci", "slots": {"destination": {"value": "cuisine"}}}, ["Salon"])
