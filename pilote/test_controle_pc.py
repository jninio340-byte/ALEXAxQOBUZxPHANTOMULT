"""Vérifications fictives du lecteur PC. Aucun appel réseau ou compte réel."""
import unittest
from unittest.mock import Mock, call, patch

from controle_pc import commande_pc
from lambda_function import MEDIA, Refus


PC = "pc-fictif"
QOBUZ = "qobuz--fictif01"
ETAT = {"player_id": PC, "provider": "sendspin", "type": "player", "available": True,
        "device_info": {"model": "Web Player"}, "enabled": True,
        "active_source": PC, "active_output_protocol": "native", "playback_state": "paused", "volume_level": 4,
        "group_members": [], "static_group_members": [], "synced_to": None, "active_group": None}
LIRE = call("players/get", player_id=PC)


def intention(nom, valeur=None):
    commande = {"name": nom}
    if valeur is not None:
        champ = "niveau" if nom == "VolumeSalon" else "recherche"
        commande["slots"] = {champ: {"name": champ, "value": valeur}}
    return commande


def morceau(genre="track", source=QOBUZ):
    return {"provider": source, "media_type": genre, "item_id": "123",
            "uri": f"{source}://{genre}/123", "is_playable": True,
            "provider_mappings": [{"provider_domain": "qobuz", "provider_instance": source,
                                   "item_id": "123", "available": True}]}


class TestControlePC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))

    def test_quatre_recherches_sur_une_instance_seulement(self):
        for action, genre in MEDIA.items():
            with self.subTest(action=action):
                resultats = {genre + "s": [morceau(genre, "qobuz--autre"), morceau(genre)]}
                appel = Mock(side_effect=[ETAT, resultats, ETAT, None])
                query = "les nuages de verre lila orme"
                reponse = commande_pc(appel, PC, QOBUZ, intention(action + "Salon", query))
                self.assertIn("Qobuz", reponse)
                self.assertEqual(appel.call_args_list, [
                    LIRE, call("music/search", search_query=query, media_types=[genre],
                               providers=[QOBUZ], limit=5),
                    LIRE, call("player_queues/play_media", queue_id=PC,
                               media=morceau(genre)["uri"], option="replace")])

    def test_resultats_sans_uri_qobuz_fiable(self):
        for item in (None, {}, morceau("album"), morceau(source="qobuz--autre"),
                     dict(morceau(), uri="https://example.invalid/son"),
                     dict(morceau(), uri=QOBUZ + "://track/123?url=autre"),
                     dict(morceau(), uri=QOBUZ + "://track/456"),
                     dict(morceau(), is_playable=False),
                     dict(morceau(), provider_mappings=[]),
                     dict(morceau(), provider_mappings=[dict(morceau()["provider_mappings"][0],
                                                             available=False)])):
            with self.subTest(item=item):
                appel = Mock(side_effect=[ETAT, {"tracks": [item]}])
                with self.assertRaises(Refus):
                    commande_pc(appel, PC, QOBUZ, intention("TitreSalon", "nom du morceau"))
                self.assertEqual(appel.call_count, 2)

    def test_zone_transfert_et_arguments_invalides_refuses_avant_reseau(self):
        appel = Mock()
        for nom in ("PauseCuisine", "MonterCuisine", "TransfererSalon", "TransfererCuisine",
                    "TitreCuisine", "Inconnu", None, 6, []):
            with self.subTest(nom=nom), self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, intention(nom))
        for terme in ("", " ", "12345", "../fichier", "a\\b", "qobuz://track/123", ".fichier",
                      "https://example.invalid", "a\nb", "x"*121, True, 7, []):
            with self.subTest(terme=terme), self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, intention("TitreSalon", terme))
        for invalide in (None, 42, [], {}, {"name": "VolumeSalon", "slots": ["1"]},
                         {"name": "TitreSalon", "slots": {"recherche": "abc"}}):
            with self.subTest(invalide=invalide), self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, invalide)
        for lecteur, source, limite in (("", QOBUZ, 5), (None, QOBUZ, 5), (PC, "autre", 5),
                                        (PC, "qobuz", 5), (PC, QOBUZ, True), (PC, QOBUZ, 6), (PC, QOBUZ, 16)):
            with self.assertRaises(Refus):
                commande_pc(appel, lecteur, source, intention("TitreSalon", "essai"), limite)
        appel.assert_not_called()

    def test_identite_groupe_volume_a_verifier_aussi_apres_recherche(self):
        for changement in ({"player_id": "autre"}, {"available": False}, {"enabled": False},
                           {"provider": "airplay"}, {"type": "group"}, {"needs_setup": True},
                           {"device_info": {"model": "TV"}}, {"active_output_protocol": "airplay"},
                           {"group_members": [PC, "autre"]}, {"static_group_members": ["autre"]},
                           {"synced_to": "autre"}, {"active_group": "groupe"},
                           {"volume_level": None}, {"volume_level": True}, {"volume_level": 6}):
            with self.subTest(changement=changement):
                mauvais = dict(ETAT, **changement)
                for reponses in ([mauvais], [ETAT, {"tracks": [morceau()]}, mauvais]):
                    appel = Mock(side_effect=reponses)
                    with self.assertRaises(Refus):
                        commande_pc(appel, PC, QOBUZ, intention("TitreSalon", "essai"))
                    self.assertEqual(appel.call_count, len(reponses))

    def test_transport_sur_la_file_du_pc(self):
        for nom, action in (("Pause", "pause"), ("Arreter", "stop"), ("Reprendre", "play"),
                            ("Suivant", "next"), ("Precedent", "previous")):
            with self.subTest(action=action):
                etat = dict(ETAT, volume_level=None) if nom in ("Pause", "Arreter") else ETAT
                appel = Mock(side_effect=[etat, None])
                commande_pc(appel, PC, QOBUZ, intention(nom + "Salon"))
                self.assertEqual(appel.call_args_list, [LIRE, call("player_queues/" + action, queue_id=PC)])
        for changement in ({"playback_state": "idle"}, {"playback_state": "playing"},
                           {"active_source": "autre"}, {"volume_level": 7}):
            appel = Mock(return_value=dict(ETAT, **changement))
            with self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, intention("ReprendreSalon"))
            self.assertEqual(appel.call_args_list, [LIRE])

    def test_volume_sur_ce_lecteur_uniquement(self):
        for nom, valeur, cible in (("Monter", None, 5), ("Baisser", None, 2),
                                   ("Volume", "0", 0), ("Volume", "5", 5)):
            appel = Mock(side_effect=[ETAT, None])
            commande_pc(appel, PC, QOBUZ, intention(nom + "Salon", valeur))
            self.assertEqual(appel.call_args_list,
                             [LIRE, call("players/cmd/volume_set", player_id=PC, volume_level=cible)])
        for valeur in ("6", "-1", "3,5", "cinq", 5, True):
            appel = Mock()
            with self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, intention("VolumeSalon", valeur))
            appel.assert_not_called()
        for valeur in (None, True, -1, 5, 6, 100):
            appel = Mock(return_value=dict(ETAT, volume_level=valeur))
            with self.assertRaises(Refus):
                commande_pc(appel, PC, QOBUZ, intention("MonterSalon"))
            self.assertEqual(appel.call_args_list, [LIRE])


if __name__ == "__main__":
    unittest.main()
