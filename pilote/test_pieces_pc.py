"""Lecteurs et serveurs fictifs. Aucun appel vers le foyer ni vers Qobuz."""
import json
import unittest
from unittest.mock import Mock, call, patch

from connexion_pc import ErreurPC
from lambda_function import Refus
from pieces_pc import (commande_piece, configurer_pieces, destination, inventaire,
                       resume_pieces)
from test_controle_pc import ETAT, PC, QOBUZ, intention, morceau


PROFIL = dict(serveur="serveur-fictif", qobuz=QOBUZ)
NATIF = dict(client="client-fictif", lecteur=PC, serveur="sendspin-fictif", sortie="sortie-fictive")
AVEC_PC = dict(PROFIL, natif=NATIF)
ACTIF = dict(ETAT, device_info=dict(model="sendspin-cli", manufacturer="sendspin-cpp-cli",
                                    identifiers={"uuid": NATIF["client"]}))


def enceinte(nom="Une", protocole="airplay"):
    lecteur = "lecteur-fictif-" + nom
    return dict(ETAT, player_id=lecteur, provider=protocole, display_name=nom,
                active_source=lecteur, volume_control="native",
                device_info=dict(model="Fictif", identifiers={"uuid": "uuid-fictif-" + nom}))


UN = enceinte()
DEUX = enceinte("Deux", "chromecast--fictif")


def lire(joueur):
    return call("players/get", player_id=joueur["player_id"])


def choix(cle, plafond=5, zone="Salon"):
    return dict(zone=zone, cle=cle, plafond=plafond)


class Pieces(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.sortie = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.liste = Mock(return_value=[UN, DEUX])
        self.un, self.deux = [e["cle"] for e in inventaire(self.liste, PROFIL)["enceintes"][1:]]
        self.profil = configurer_pieces(self.liste, PROFIL,
                                        [choix(self.un, 4), choix(self.deux, 12, "Cuisine")])

    def test_inventaire_exclut_les_autres_sendspin_et_ne_transmet_pas_les_identifiants(self):
        liste = Mock(return_value=[dict(ETAT, player_id="navigateur"), ACTIF, UN, DEUX, enceinte("Trois", "dlna"),
                                   enceinte("Quatre", "sonos"), dict(UN, provider="universal_group"),
                                   dict(UN, private=True), None, {}])
        donnees = inventaire(liste, AVEC_PC)
        liste.assert_called_once_with("players/all", return_disabled=True, return_unavailable=True)
        self.assertEqual(donnees["pieces"], [dict(choix("pc"), nom="Ce PC")])
        sorties = donnees["enceintes"]
        self.assertEqual([e["protocole"] for e in sorties], ["Sendspin", "AirPlay", "Google Cast", "DLNA", "Sonos"])
        self.assertEqual([e["maximum"] for e in sorties], [5, 15, 15, 15, 15])
        self.assertTrue(all(e["disponible"] and not e["raison"] for e in sorties))
        self.assertNotIn("fictif", json.dumps(donnees))
        self.sortie.assert_called_once_with(NATIF)

    def test_pc_non_associe_ou_au_repos_et_profil_sans_lecteur_web(self):
        self.assertFalse(inventaire(self.liste, PROFIL)["enceintes"][0]["disponible"])
        with self.assertRaises(Refus):
            configurer_pieces(self.liste, PROFIL, [choix("pc")])
        for etat in ([], [dict(ACTIF, available=False)]):
            service = Mock(return_value=etat)
            pc = inventaire(service, AVEC_PC)["enceintes"][0]
            self.assertTrue(pc["disponible"])
            self.assertEqual(pc["volume"], -1)
            self.assertTrue(pc["raison"])
            profil = configurer_pieces(service, AVEC_PC, [choix("pc", 3)])
            self.assertEqual(resume_pieces(profil)[0]["plafond"], 3)
        self.sortie.assert_not_called()
        self.assertEqual(destination(Mock(return_value=UN), self.profil, "Salon"), UN)
        self.assertEqual(destination(Mock(return_value=ETAT), dict(PROFIL, lecteur=PC), "Salon"), ETAT)

    def test_affectation_opaque_sur_le_serveur_associe_avec_relecture_et_sans_modification(self):
        self.assertNotIn("pieces", PROFIL)
        entree = dict(choix(self.un), lecteur="autre", nom="autre", protocole="autre")
        del entree["plafond"]
        profil = configurer_pieces(self.liste, PROFIL, [entree])
        self.assertEqual(resume_pieces(profil), [dict(choix(self.un), nom=UN["display_name"])])
        self.assertNotIn("fictif", json.dumps(resume_pieces(profil)))
        self.assertEqual(destination(Mock(return_value=dict(UN, name="Nouveau nom")), profil, "Salon"), UN | {"name": "Nouveau nom"})
        with self.assertRaises(Refus):
            configurer_pieces(self.liste, dict(PROFIL, serveur="autre-serveur"), [entree])
        for joueurs in ([], [UN, UN], [dict(UN, available=False)],
                        [dict(UN, device_info=DEUX["device_info"])], [DEUX]):
            with self.subTest(joueurs=joueurs), self.assertRaises(Refus):
                configurer_pieces(Mock(return_value=joueurs), PROFIL, [entree])
        with self.assertRaises(Refus):
            destination(Mock(return_value=UN), dict(profil, serveur="autre"), "Salon")

    def test_refus_lecteur_ambigu_groupes_plafonds_et_choix_incoherents(self):
        api = Mock()
        for pieces in (None, {}, [], [None], [choix(self.un, 5, "Cuisine")], [choix(self.un, 5, "Bain")],
                       [choix(self.un), choix(self.deux)], [choix(self.un), choix(self.un, 4, "Cuisine")],
                       [choix("pc"), choix("pc", 4, "Cuisine")], [choix(UN["player_id"])],
                       [choix("pc", 6)], [choix(self.un, 16)], [choix(self.un, 0)],
                       [choix(self.un, True)], [choix(self.un, "4")]):
            with self.subTest(pieces=pieces), self.assertRaises(Refus):
                configurer_pieces(api, AVEC_PC, pieces)
        api.assert_not_called()
        variante = dict(DEUX, device_info=UN["device_info"])
        api.return_value = [UN, variante]
        autre = inventaire(api, PROFIL)["enceintes"][-1]
        with self.assertRaisesRegex(Refus, "même enceinte"):
            configurer_pieces(api, PROFIL, [choix(self.un), choix(autre["cle"], 4, "Cuisine")])
        for pieces in (None, {}, [], {"Salon": dict(choix("pc"))}, {"Salon": dict(choix("pc", 9), nom="PC")}):
            with self.subTest(pieces=pieces), self.assertRaises(Refus):
                commande_piece(api, dict(AVEC_PC, pieces=pieces), intention("PauseSalon"))

    def test_inventaire_explique_les_refus_sans_permettre_la_selection(self):
        for delta in (dict(available=False), dict(needs_setup=True), dict(enabled=False),
                      dict(type="group"), dict(active_group="groupe"), dict(group_members=["autre"]),
                      dict(static_group_members=["autre"]), dict(synced_to="autre"),
                      dict(active_source="radio"), dict(volume_control="fake"), dict(volume_control="none"),
                      dict(volume_level=True), dict(volume_level=None), dict(active_output_protocol="autre"),
                      dict(device_info={"identifiers": {"ip_address": "192.168.3.2"}})):
            with self.subTest(delta=delta):
                api = Mock(return_value=[dict(UN, **delta)])
                fiche = inventaire(api, PROFIL)["enceintes"][1]
                self.assertFalse(fiche["disponible"])
                self.assertTrue(fiche["raison"])
                with self.assertRaises(Refus):
                    configurer_pieces(api, PROFIL, [choix(fiche["cle"])])

    def test_protocole_lie_et_changement_du_controle_volume(self):
        protocole = dict(available=True, output_protocol_id="sortie-test", protocol_domain="airplay")
        ma = dict(UN, active_output_protocol="sortie-test", volume_control="sortie-test",
                  output_protocols=[protocole])
        self.assertEqual(destination(Mock(return_value=ma), self.profil, "Salon"), ma)
        for delta in (dict(output_protocols=[]), dict(volume_control="autre"),
                      dict(output_protocols=[dict(protocole, available=False)])):
            with self.assertRaises(Refus):
                destination(Mock(return_value=dict(ma, **delta)), self.profil, "Salon")

    def test_seule_la_piece_demandee_recoit_la_commande_avec_son_plafond(self):
        for zone, joueur, plafond in (("Salon", UN, 4), ("Cuisine", DEUX, 12)):
            api = Mock(side_effect=[joueur, None])
            cmd = dict(name="Volume" + zone, slots={"niveau": {"value": str(plafond)}},
                       lecteur=PC, plafond=15)
            commande_piece(api, self.profil, cmd)
            self.assertEqual(api.call_args_list, [lire(joueur), call("players/cmd/volume_set",
                              player_id=joueur["player_id"], volume_level=plafond)])
            cmd["slots"]["niveau"]["value"] = str(plafond + 1)
            api.reset_mock()
            with self.assertRaises(Refus):
                commande_piece(api, self.profil, cmd)
            api.assert_not_called()
        seul = configurer_pieces(self.liste, PROFIL, [choix(self.un)])
        for nom in ("TransfererSalon", "TransfererCuisine", "PauseCuisine", "Intrus", [], None):
            with self.assertRaises(Refus):
                commande_piece(api, seul, intention(nom))
        api.assert_not_called()
        self.sortie.assert_not_called()

    def test_pc_en_cuisine_selectionne_une_seule_sortie_et_verifie_le_client_natif(self):
        profil = configurer_pieces(self.liste, AVEC_PC, [choix(self.un), choix("pc", 3, "Cuisine")])
        api = Mock(side_effect=[ACTIF, None])
        commande_piece(api, profil, intention("BaisserCuisine"))
        self.assertEqual(api.call_args_list, [lire(ACTIF), call("players/cmd/volume_set",
                                                              player_id=PC, volume_level=2)])
        self.sortie.assert_called_once_with(NATIF)
        with self.assertRaises(Refus):
            destination(Mock(return_value=ETAT), profil, "Cuisine")
        self.sortie.side_effect = ErreurPC("Indisponible")
        with self.assertRaises(ErreurPC):
            destination(Mock(return_value=ACTIF), profil, "Cuisine")
        self.assertEqual(destination(Mock(return_value=UN), profil, "Salon"), UN)

    def test_lecture_qobuz_revalide_cible_et_volume_apres_recherche(self):
        recherche = {"tracks": [morceau()]}
        cmd = intention("TitreCuisine", "Titre fictif")
        api = Mock(side_effect=[DEUX, recherche, DEUX, None])
        commande_piece(api, self.profil, cmd)
        self.assertEqual(api.call_args_list, [lire(DEUX), call("music/search", search_query="Titre fictif",
                         media_types=["track"], providers=[QOBUZ], limit=5), lire(DEUX),
                         call("player_queues/play_media", queue_id=DEUX["player_id"],
                              media=morceau()["uri"], option="replace")])
        for delta in (dict(volume_level=13), dict(volume_level=None), dict(volume_level=False),
                      dict(active_group="autre"), dict(available=False), dict(provider="dlna"),
                      dict(device_info=UN["device_info"]), dict(player_id=PC)):
            with self.subTest(delta=delta):
                api = Mock(side_effect=[DEUX, recherche, dict(DEUX, **delta)])
                with self.assertRaises(Refus):
                    commande_piece(api, self.profil, cmd)
                self.assertEqual(api.call_count, 3)
        api = Mock(side_effect=[DEUX, {"tracks": [morceau(source="qobuz--autre")]}])
        with self.assertRaises(Refus):
            commande_piece(api, self.profil, cmd)
        self.assertEqual(api.call_count, 2)

    def test_pause_meme_si_volume_inconnu_et_reprise_sur_file_qobuz_uniquement(self):
        api = Mock(side_effect=[dict(UN, volume_level=None), None])
        commande_piece(api, self.profil, intention("PauseSalon"))
        cible = UN["player_id"]
        self.assertEqual(api.call_args_list, [lire(UN), call("player_queues/pause", queue_id=cible)])
        item = dict(media_item=morceau(), queue_id=cible, streamdetails=dict(provider=QOBUZ))
        file = dict(queue_id=cible, current_item=item, next_item=item, current_index=1)
        for action, ordre in (("Reprendre", "play"), ("Suivant", "next"), ("Precedent", "previous")):
            etapes = [file, [item]] if action == "Precedent" else [file]
            api = Mock(side_effect=etapes + [UN, None])
            commande_piece(api, self.profil, intention(action + "Salon"))
            self.assertEqual(api.call_args_list[-1], call("player_queues/" + ordre, queue_id=cible))
        for delta in (dict(queue_id=PC), dict(current_item=None), dict(next_item=None),
                      dict(next_item=dict(item, media_item=morceau(source="qobuz--autre"))),
                      dict(current_item=dict(item, streamdetails=dict(provider="autre")))):
            api = Mock(return_value=dict(file, **delta))
            with self.assertRaises(Refus):
                commande_piece(api, self.profil, intention("SuivantSalon"))
            self.assertEqual(api.call_args_list, [call("player_queues/get", queue_id=cible)])

    def test_pistes_bibliotheque_verifient_le_flux_reel_ou_une_seule_source_possible(self):
        cible = UN["player_id"]
        mapping = morceau()["provider_mappings"][0]
        autre = dict(mapping, provider_instance="qobuz--autre", item_id="456")
        # L’élément 77 de la bibliothèque correspond au titre 123 dans Qobuz.
        piste = dict(morceau(), provider="library", item_id="77", uri="library://track/77")
        flux = dict(provider=QOBUZ, media_type="track", item_id="123")
        courant = dict(queue_id=cible, streamdetails=flux,
                       media_item=dict(piste, provider_mappings=[mapping, autre]))
        attendu = dict(queue_id=cible, media_item=piste)
        file = dict(queue_id=cible, current_item=courant, next_item=attendu, current_index=1)
        for action, ordre in (("Reprendre", "play"), ("Suivant", "next"), ("Precedent", "previous")):
            etapes = [file, [attendu]] if action == "Precedent" else [file]
            api = Mock(side_effect=etapes + [UN, None])
            commande_piece(api, self.profil, intention(action + "Salon"))
            self.assertEqual(api.call_args_list[-1], call("player_queues/" + ordre, queue_id=cible))

        for invalide in (
                dict(courant, streamdetails=None), dict(courant, streamdetails={}),
                dict(courant, streamdetails=dict(flux, item_id="77")),
                dict(courant, streamdetails=dict(flux, provider="qobuz--autre", item_id="456")),
                dict(courant, streamdetails=dict(flux, media_type="radio")),
                dict(courant, media_item=dict(piste, provider_mappings=[])),
                dict(courant, media_item=dict(piste, provider_mappings=[dict(mapping, available=False)])),
                dict(attendu, media_item=dict(piste, provider_mappings=[autre])),
                dict(attendu, media_item=dict(piste, provider_mappings=[dict(mapping, provider_domain="radio")])),
                dict(attendu, media_item=dict(piste, uri="library://track/78")),
                dict(attendu, media_item=dict(piste, provider="autre")),
                dict(attendu, available=False),
                dict(attendu, media_item=morceau(), streamdetails=dict(flux, item_id="456"))):
            with self.subTest(invalide=invalide):
                api = Mock(return_value=dict(file, next_item=invalide))
                with self.assertRaises(Refus):
                    commande_piece(api, self.profil, intention("SuivantSalon"))
                self.assertEqual(api.call_args_list, [call("player_queues/get", queue_id=cible)])


if __name__ == "__main__":
    unittest.main()
