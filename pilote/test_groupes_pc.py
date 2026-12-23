"""Groupe de démonstration MA 2.11, serveurs et lecteurs entièrement fictifs."""
from copy import deepcopy
import unittest
from unittest.mock import Mock, call, patch

from connexion_pc import ErreurPC
from groupes_pc import commande_groupe, etat_groupe
from lambda_function import Refus
from pieces_pc import configurer_pieces, inventaire
from test_controle_pc import QOBUZ, intention, morceau
from test_pieces_pc import ACTIF, AVEC_PC, DEUX, PROFIL, UN, choix, enceinte


GID = "groupe-exemple"
IDS = [UN["player_id"], DEUX["player_id"]]
ZONES = ["Séjour", "Terrasse"]


def profil_groupe(profil=PROFIL, avec_pc=False):
    candidats = Mock(return_value=[UN, DEUX])
    _, un, deux = inventaire(candidats, profil)["enceintes"]
    return configurer_pieces(candidats, profil, [
        choix("pc" if avec_pc else un["cle"], 4, ZONES[0]), choix(deux["cle"], 9, ZONES[1])])


def groupe(**champs):
    g = dict(player_id=GID, provider="universal_group", type="group", available=True, enabled=True,
             needs_setup=False, active_source=GID, active_group=None, synced_to=None, private=False,
             group_members=IDS.copy(), static_group_members=IDS.copy(), playback_state="paused",
             supported_features=["play_media", "volume_set"], volume_level=None, group_volume=6)
    g.update(champs)
    return g


class Groupe(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.verifier_pc = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.s = Mock(side_effect=self.serveur)
        self.profil = profil_groupe()
        self.liste = [groupe(), deepcopy(UN), dict(DEUX, volume_level=6)]
        self.fixe = {"dynamic_members": False, "group_members": IDS.copy()}
        self.apres_recherche = lambda: None
        self.source = QOBUZ
        self.ecritures = []

    def serveur(self, action, **args):
        if action == "players/all":
            self.assertEqual(args, {"return_disabled": True, "return_unavailable": True})
            return deepcopy(self.liste)
        if action == "config/players/get_value":
            if self.fixe is None:
                raise ErreurPC("Profil sans autorisation")
            return self.fixe[args["key"]]
        if action == "music/search":
            self.assertEqual(args["providers"], [QOBUZ])
            self.apres_recherche()
            return dict(tracks=[morceau(source=self.source)])
        if action == "player_queues/get":
            self.assertEqual(args["queue_id"], GID)
            item = dict(queue_id=GID, media_item=morceau(source=self.source))
            return dict(queue_id=GID, current_item=item, next_item=item)
        self.ecritures.append(call(action, **args))

    def envoyer(self, nom="TitreSalon", **kwargs):
        return commande_groupe(self.s, self.profil, intention(nom, "Nuages"), ZONES, **kwargs)

    def test_file_unique_meme_si_ordre_des_pieces_inverse(self):
        g = etat_groupe(self.s, self.profil, ZONES[::-1])
        self.assertEqual((g["player_id"], g["volume_level"], g["plafond"]), (GID, 6, 9))
        self.assertFalse(self.ecritures)
        self.assertIn("file commune", self.envoyer())
        self.assertEqual(self.ecritures, [call("player_queues/play_media", queue_id=GID,
                                             media=morceau()["uri"], option="replace")])
        self.verifier_pc.assert_not_called()

    def test_plafond_etendu_du_groupe_preserve_la_limite_de_chaque_membre(self):
        premier = self.profil["pieces"][ZONES[0]]
        self.profil["sorties_100"] = [premier["cle"]]
        premier["plafond"] = 100
        self.liste[1]["volume_level"] = 100
        self.assertEqual(etat_groupe(self.s, self.profil, ZONES)["plafond"], 100)
        self.assertIn("file commune", self.envoyer())
        self.ecritures.clear()
        self.liste[2]["volume_level"] = 10  # Au-dessus du plafond individuel de 9.
        with self.assertRaises(Refus):
            self.envoyer()
        self.assertFalse(self.ecritures)
        self.envoyer("PauseSalon")
        self.assertEqual(self.ecritures, [call("player_queues/pause", queue_id=GID)])

    def test_selection_du_foyer_stricte(self):
        for zones in ([], ["Séjour"], None, "Séjour", ["Séjour", "Séjour"], ["Salon", "Terrasse"],
                      ["Séjour", DEUX["player_id"]], ["Séjour", {}]):
            with self.subTest(zones=zones), self.assertRaises(Refus):
                etat_groupe(self.s, self.profil, zones)
        for nom in ("Inconnu", "VolumeSalon", "BaisserCuisine", "MonterSalon", "TransfererCuisine"):
            with self.subTest(nom=nom), self.assertRaises(Refus):
                self.envoyer(nom)
        self.s.assert_not_called()

    def test_groupe_dynamique_incomplet_ambigue_ou_imbrique_refuse(self):
        for variante in ([], [groupe(), groupe(player_id="autre")],
                         [groupe(provider="sonos")], [groupe(type="player")],
                         [groupe(enabled=False)], [groupe(available=False)], [groupe(private=True)],
                         [groupe(group_members=IDS[:1])], [groupe(group_members=IDS + ["inconnu"])],
                         [groupe(static_group_members=IDS + ["autre"])],
                         [groupe(static_group_members=IDS + IDS)], [groupe(active_group="ailleurs")],
                         [groupe(synced_to="ailleurs")], [groupe(active_source="radio")],
                         [groupe(supported_features=["set_members"])],
                         [groupe(), dict(enceinte("Bureau"), active_group=GID)],
                         [groupe(), dict(enceinte("Bureau"), synced_to=IDS[0])]):
            self.liste = [*variante, UN, DEUX]
            with self.subTest(variante=variante), self.assertRaises(Refus):
                self.envoyer()
        self.assertFalse(self.ecritures)

    def test_parametres_persistants_explicites_obligatoires(self):
        for valeur in (None, True, 0, "false"):
            self.fixe["dynamic_members"] = valeur
            with self.subTest(valeur=valeur), self.assertRaises(Refus):
                self.envoyer()
        self.fixe = {"dynamic_members": False, "group_members": IDS + ["inconnu"]}
        with self.assertRaises(Refus):
            self.envoyer()
        self.fixe = None
        with self.assertRaises(Refus):
            self.envoyer()
        self.assertFalse(self.ecritures)

    def test_relecture_apres_recherche_des_identites_liens_et_volumes(self):
        for changements in (dict(available=False), dict(enabled=False), dict(needs_setup=True),
                            dict(powered=False), dict(active_group="inconnu"), dict(provider="dlna"),
                            dict(volume_level=5), dict(volume_level=None), dict(volume_level=True),
                            dict(type="group"), dict(active_source="inconnu"), dict(synced_to=IDS[1]),
                            dict(group_members=IDS), dict(static_group_members=IDS),
                            dict(device_info=DEUX["device_info"]), dict(volume_control="none")):
            self.liste[1] = UN.copy()
            self.apres_recherche = lambda: self.liste[1].update(changements)
            with self.subTest(champs=changements), self.assertRaises(Refus):
                self.envoyer()
        self.liste[1] = UN.copy()
        self.apres_recherche = lambda: self.liste[0].update(player_id="autre", active_source="autre")
        with self.assertRaises(Refus):
            self.envoyer()
        self.assertFalse(self.ecritures)

    def test_commandes_sur_la_file_du_groupe_et_limites_qobuz(self):
        for lecteur in self.liste[1:]:
            lecteur.update(active_group=GID, active_source=GID)
        for action, commande in (("ReprendreSalon", "play"), ("SuivantSalon", "next"),
                                 ("PauseSalon", "pause"), ("ArreterSalon", "stop")):
            self.envoyer(action)
            self.assertEqual(self.ecritures.pop(), call("player_queues/" + commande, queue_id=GID))
        self.source = "qobuz--autre"
        for action in ("TitreSalon", "ReprendreSalon", "SuivantSalon"):
            with self.assertRaises(Refus):
                self.envoyer(action)
        self.source = QOBUZ
        with self.assertRaises(Refus):
            self.envoyer(selection="a" * 64)
        self.assertFalse(self.ecritures)
        self.liste[1]["volume_level"] = None
        self.envoyer("ArreterSalon")
        self.assertEqual(self.ecritures, [call("player_queues/stop", queue_id=GID)])

    def test_groupement_synchronise_reciproque_seulement(self):
        self.liste[0]["provider"] = "sync_group"
        self.liste[1].update(active_group=GID, active_source=GID, group_members=IDS)
        self.liste[2].update(active_group=GID, active_source=GID, synced_to=IDS[0])
        self.envoyer("PauseSalon")
        self.assertEqual(self.ecritures.pop(), call("player_queues/pause", queue_id=GID))
        for maitre in ("absent", None, IDS[1]):
            self.liste[2]["synced_to"] = maitre
            with self.assertRaises(Refus):
                self.envoyer()
        self.liste[2]["synced_to"] = IDS[0]
        self.liste[1]["group_members"] = IDS + ["non-associe"]
        with self.assertRaises(Refus):
            self.envoyer()
        self.assertFalse(self.ecritures)

    def test_sortie_pc_verifiee_avant_chaque_lecture_du_groupe(self):
        self.profil = profil_groupe(AVEC_PC, avec_pc=True)
        ids = [ACTIF["player_id"], IDS[1]]
        self.liste = [groupe(group_members=ids, static_group_members=ids), ACTIF.copy(), DEUX]
        self.fixe["group_members"] = ids
        self.envoyer()
        self.assertGreaterEqual(self.verifier_pc.call_count, 2)
        self.assertEqual(len(self.ecritures), 1)
        self.liste[1]["device_info"] = UN["device_info"]
        with self.assertRaises(Refus):
            self.envoyer()
        self.assertEqual(len(self.ecritures), 1)
