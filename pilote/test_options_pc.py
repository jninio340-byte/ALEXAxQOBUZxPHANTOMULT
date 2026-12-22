"""Options de lecture d’une pièce sur un serveur et des sorties fictifs."""
from copy import deepcopy
import unittest
from unittest.mock import Mock, call, patch

from controle_pc import resultats_qobuz
from lambda_function import Refus
from options_pc import OPTIONS, option_pc
from pieces_pc import configurer_pieces, inventaire
from test_controle_pc import PC, QOBUZ, morceau
from test_pieces_pc import ACTIF, AVEC_PC, PROFIL, UN, choix


class Options(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch("options_pc.time.sleep"))
        self.sortie = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.son = self.enterContext(patch("options_pc.verifier_sortie", side_effect=self.statut))
        self.service = Mock(side_effect=self.serveur)
        self.profil = AVEC_PC.copy()
        self.joueur = dict(ACTIF, mute_control="native", volume_control="native", volume_muted=False,
                           current_media=dict(queue_item_id="item-fictif"))
        self.piste = dict(morceau(), name="Une chanson", artists=[{"name": "Lila Orme"}])
        self.item = dict(queue_id=PC, queue_item_id="item-fictif", media_item=self.piste)
        self.file = dict(queue_id=PC, current_item=self.item, active=True, items=1, state="paused")
        self.titres = [self.item]
        self.recherche = [morceau()]
        self.ecritures = []
        self.apres = lambda: None
        self.confirme = True

    def statut(self, natif):
        return dict(player_muted=str(int(self.joueur["volume_muted"])),
                    player_volume=str(self.joueur["volume_level"]))

    def serveur(self, action, **args):
        if action == "players/get":
            self.assertEqual(args, dict(player_id=self.joueur["player_id"]))
            return deepcopy(self.joueur)
        if action == "player_queues/get":
            return deepcopy(self.file)
        if action == "player_queues/items":
            i = args["offset"]
            return deepcopy(self.titres[i:i+args["limit"]])
        if action == "music/search":
            self.assertEqual(args["providers"], [QOBUZ])
            self.assertEqual(args["media_types"], ["track"])
            self.apres()
            return dict(tracks=deepcopy(self.recherche))
        self.ecritures.append(call(action, **args))
        if self.confirme and action == "players/cmd/volume_mute":
            self.joueur.update(volume_muted=args["muted"])
        if self.confirme and action == "players/cmd/volume_set":
            self.joueur.update(volume_level=args["volume_level"])

    def appliquer(self, action, valeur="", selection=None):
        return option_pc(self.service, self.profil, "Salon", action, valeur, selection)

    def test_commande_source_et_zone_controlees(self):
        self.assertEqual(len(OPTIONS), 10)
        for action in ("Lecture", None, {}, "Transfert"):
            with self.subTest(action=action), self.assertRaises(Refus):
                self.appliquer(action)
        with self.assertRaises(Refus):
            option_pc(self.service, self.profil, "Inconnue", "Muet")
        with self.assertRaises(Refus):
            option_pc(self.service, dict(self.profil, qobuz="autre"), "Salon", "Son")
        self.service.assert_not_called()
        for action in OPTIONS:
            with self.subTest(action=action), self.assertRaises(Refus):
                self.joueur["active_group"] = "autre-groupe"
                self.appliquer(action)
        self.assertFalse(self.ecritures)

    def test_ordre_et_repetition_verifient_toute_la_file(self):
        self.file.update(items=42)
        self.titres = [self.item] * 42
        options = [("Aleatoire", "shuffle", {"shuffle_enabled": True}),
                   ("Ordre", "shuffle", {"shuffle_enabled": False}),
                   ("RepeterTitre", "repeat", {"repeat_mode": "one"}),
                   ("RepeterFile", "repeat", {"repeat_mode": "all"}),
                   ("FinRepetition", "repeat", {"repeat_mode": "off"})]
        for action, operation, args in options:
            self.assertTrue(self.appliquer(action))
            self.assertEqual(self.ecritures.pop(), call("player_queues/" + operation, queue_id=PC, **args))
        self.assertIn(call("player_queues/items", queue_id=PC, offset=40, limit=2), self.service.call_args_list)
        self.titres[-1] = dict(self.item, media_item=morceau(source="autre"))
        with self.assertRaises(Refus):
            self.appliquer("Aleatoire")
        self.titres.pop()
        with self.assertRaises(Refus):
            self.appliquer("RepeterFile")
        self.assertFalse(self.ecritures)

    def test_aucun_changement_de_file_mixte_dynamique_ou_hors_limite(self):
        for champ in (dict(queue_id="autre"), dict(available=False), dict(is_dynamic=True),
                      dict(items=False), dict(items=-1), dict(items=None)):
            self.file.update(champ)
            for action in ("Aleatoire", "RepeterTitre", "Ajouter"):
                with self.subTest(champ=champ, action=action), self.assertRaises(Refus):
                    self.appliquer(action, "Nuages")
            self.file.update(queue_id=PC, available=True, is_dynamic=False, items=1)
        for volume in (None, 6, True, -1):
            self.joueur["volume_level"] = volume
            for action in ("Ordre", "RepeterFile", "Ajouter", "Son"):
                with self.subTest(volume=volume, action=action), self.assertRaises(Refus):
                    self.appliquer(action, "Nuages")
        self.assertFalse(self.ecritures)

    def test_titre_et_artiste_ne_lisent_pas_les_anciennes_metadonnees(self):
        self.assertEqual(self.appliquer("Info"), "Une chanson par Lila Orme est en pause.")
        self.joueur.update(playback_state="playing")
        self.file.update(state="playing")
        self.assertEqual(self.appliquer("Info"), "Une chanson par Lila Orme.")
        for mauvais in (dict(active=False), dict(state="idle"), dict(current_item=None),
                        dict(current_item=dict(self.item, queue_id="autre")),
                        dict(current_item=dict(self.item, queue_item_id="autre")),
                        dict(current_item=dict(self.item, media_item=morceau(source="autre")))):
            avant = self.file.copy()
            self.file.update(mauvais)
            for action in ("Info", "Favori", "Son"):
                with self.subTest(action=action, champ=list(mauvais)), self.assertRaises(Refus):
                    self.appliquer(action)
            self.file = avant
        self.assertFalse(self.ecritures)

    def test_favori_utilise_l_identite_qobuz_meme_en_bibliotheque(self):
        self.appliquer("Favori")
        self.assertEqual(self.ecritures.pop(), call("music/favorites/add_item", item=morceau()["uri"]))
        self.piste.update(provider="library", item_id="456", uri="library://track/456")
        self.appliquer("Favori")
        self.assertEqual(self.ecritures.pop(), call("music/favorites/add_item", item=morceau()["uri"]))
        self.piste.update(favorite=True)
        self.assertIn("déjà", self.appliquer("Favori"))
        self.piste["provider_mappings"].append(dict(provider_instance="autre", available=False))
        with self.assertRaises(Refus):
            self.appliquer("Favori")
        self.assertFalse(self.ecritures)

    def test_ajout_choisi_ou_vocal_sans_demarrer(self):
        autre = morceau()
        autre.update(item_id="42", uri=f"{QOBUZ}://track/42")
        autre["provider_mappings"][0]["item_id"] = "42"
        self.recherche.append(autre)
        self.file.update(items=0, current_item=None, state="idle", active=False)
        cle = list(resultats_qobuz(self.service, QOBUZ, "track", "Nuages"))[1][0]
        self.appliquer("Ajouter", "Nuages", cle)
        self.appliquer("Ajouter", "Nuages")
        self.assertEqual(self.ecritures, [call("player_queues/play_media", queue_id=PC, media=m["uri"],
                                              option="add") for m in (autre, self.recherche[0])])
        self.ecritures.clear()
        for valeur, selection in (("Nuages", ""), ("Nuages", "a" * 64), ("Autre", cle),
                                  ("https://example.org", None), ("", None)):
            with self.subTest(valeur=valeur), self.assertRaises(Refus):
                self.appliquer("Ajouter", valeur, selection)
        self.recherche = [morceau(source="autre")]
        with self.assertRaises(Refus):
            self.appliquer("Ajouter", "Nuages")
        self.assertFalse(self.ecritures)

    def test_ajout_relit_destination_et_plafond_apres_recherche(self):
        for changement in (dict(volume_level=9), dict(synced_to="autre"), dict(active_group="autre")):
            etat = self.joueur.copy()
            self.apres = lambda: self.joueur.update(changement)
            with self.assertRaises(Refus):
                self.appliquer("Ajouter", "Nuages")
            self.joueur = etat
        self.assertFalse(self.ecritures)

    def test_sourdine_native_et_retablissement_confirme_sans_changer_le_volume(self):
        self.assertIn("coupé", self.appliquer("Muet"))
        self.assertIn("déjà", self.appliquer("Muet"))
        self.assertIn("désactivée", self.appliquer("Son"))
        self.assertIn("déjà", self.appliquer("Son"))
        self.assertEqual(self.ecritures, [call("players/cmd/volume_mute", player_id=PC, muted=m)
                                          for m in (True, False)])
        self.assertTrue(self.son.called)

    def test_volume_eleve_accepte_coupure_refuse_retablissement(self):
        self.joueur.update(volume_level=44)
        self.appliquer("Muet")
        self.assertEqual(self.ecritures.pop(), call("players/cmd/volume_mute", player_id=PC, muted=True))
        for niveau in (0, 6, None):
            self.joueur.update(volume_level=niveau)
            with self.assertRaises(Refus):
                self.appliquer("Son")
        self.joueur.update(volume_level=4)
        self.son.side_effect = None
        self.son.return_value = {"player_volume": "9", "player_muted": "1"}
        with self.assertRaises(Refus):
            self.appliquer("Son")
        self.assertFalse(self.ecritures)

    def test_plafond_personnalise_sur_enceinte_et_sourdine_non_confirmee(self):
        self.joueur = dict(UN, mute_control="native", volume_muted=True, playback_state="idle")
        self.file.update(queue_id=UN["player_id"])
        liste = Mock(return_value=[self.joueur])
        cle = inventaire(liste, PROFIL)["enceintes"][1]["cle"]
        self.profil = configurer_pieces(liste, PROFIL, [choix(cle, 3)])
        with self.assertRaises(Refus):
            self.appliquer("Son")
        self.assertFalse(self.ecritures)
        self.joueur.update(volume_level=3)
        self.confirme = False
        with self.assertRaisesRegex(Refus, "Commande envoyée"):
            self.appliquer("Son")
        self.assertEqual(self.ecritures, [call("players/cmd/volume_mute", player_id=UN["player_id"],
                                              muted=False)])
        self.son.assert_not_called()

    def test_sourdine_simulee_jamais_de_retablissement_implicite(self):
        self.joueur.update(mute_control="fake")
        self.assertIn("zéro", self.appliquer("Muet"))
        with self.assertRaises(Refus):
            self.appliquer("Son")
        self.assertEqual(self.ecritures, [call("players/cmd/volume_set", player_id=PC, volume_level=0)])
        self.joueur.update(volume_control="autre-lecteur")
        with self.assertRaises(Refus):
            self.appliquer("Muet")
        self.assertEqual(len(self.ecritures), 1)
