"""Lecteurs et serveurs fictifs. Aucun appel vers le foyer ni vers Qobuz."""
import json
import threading
import unittest
from unittest.mock import Mock, call, patch

from connexion_pc import ErreurPC, MusicAssistant
from controle_pc import resultats_qobuz
from lambda_function import Refus
from pieces_pc import (cle_nom, commande_piece, commande_pieces, configurer_pieces, destination,
                       inventaire, nom_piece, resume_pieces)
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

    def test_maximum_20_reserve_a_une_enceinte_sans_changer_le_plafond_initial(self):
        autorise = dict(PROFIL, sortie_20=self.un)
        fiches = inventaire(self.liste, autorise)["enceintes"]
        self.assertEqual({f["cle"]: f["maximum"] for f in fiches}, {"pc": 5, self.un: 20, self.deux: 15})
        initial = configurer_pieces(self.liste, autorise, [dict(cle=self.un, zone="Salon")])
        self.assertEqual(resume_pieces(initial)[0]["plafond"], 5)
        for plafond in range(1, 21):
            with self.subTest(plafond=plafond):
                profil = configurer_pieces(self.liste, initial, [choix(self.un, plafond)])
                self.assertEqual(resume_pieces(profil)[0]["plafond"], plafond)
        for plafond in (0, 21, True, "20"):
            with self.subTest(plafond=plafond), self.assertRaises(Refus):
                configurer_pieces(self.liste, autorise, [choix(self.un, plafond)])

    def test_volume_20_uniquement_sur_la_sortie_autorisee_et_reglee_a_20(self):
        profil = configurer_pieces(self.liste, dict(PROFIL, sortie_20=self.un),
                                   [choix(self.un, 20), choix(self.deux, 15, "Cuisine")])
        api = Mock(side_effect=[UN, None])
        commande_piece(api, profil, intention("VolumeSalon", "20"))
        self.assertEqual(api.call_args_list,
                         [lire(UN), call("players/cmd/volume_set", player_id=UN["player_id"], volume_level=20)])
        reduit = configurer_pieces(self.liste, profil, [choix(self.un, 5)])
        revoque = profil.copy()
        del revoque["sortie_20"]
        for foyer, zone, niveau in ((profil, "Salon", 21), (profil, "Cuisine", 16),
                                    (reduit, "Salon", 20), (revoque, "Salon", 20)):
            with self.subTest(zone=zone, niveau=niveau):
                api = Mock()
                with self.assertRaises(Refus):
                    commande_piece(api, foyer, intention("Volume" + zone, str(niveau)))
                api.assert_not_called()

    def test_une_requete_ne_peut_ni_accorder_ni_deplacer_le_maximum_20(self):
        for foyer, cle, maximum in ((PROFIL, self.un, 15), (dict(PROFIL, sortie_20=self.un), self.deux, 15),
                                    (dict(AVEC_PC, sortie_20=self.un), "pc", 5),
                                    (dict(AVEC_PC, sortie_20="pc"), "pc", 5)):
            with self.subTest(autorisation=foyer.get("sortie_20"), cle=cle):
                fiches = inventaire(self.liste, foyer)["enceintes"]
                self.assertEqual(next(f["maximum"] for f in fiches if f["cle"] == cle), maximum)
                with self.assertRaises(Refus):
                    configurer_pieces(self.liste, foyer, [dict(choix(cle, maximum + 1), sortie_20=cle)])
                profil = configurer_pieces(self.liste, foyer, [dict(choix(cle, maximum), sortie_20=cle)])
                self.assertEqual(profil.get("sortie_20"), foyer.get("sortie_20"))
                demande = dict(intention("VolumeSalon", "20"), sortie_20=cle, plafond=20)
                api = Mock()
                with self.assertRaises(Refus):
                    commande_piece(api, profil, demande)
                api.assert_not_called()

    def test_maximum_20_non_transposable_a_un_autre_serveur(self):
        autorise = dict(PROFIL, sortie_20=self.un)
        autre = dict(autorise, serveur="autre-serveur-fictif")
        fiche = inventaire(self.liste, autre)["enceintes"][1]
        self.assertNotEqual(fiche["cle"], self.un)
        self.assertEqual(fiche["maximum"], 15)
        for cle in (self.un, fiche["cle"]):
            with self.subTest(cle=cle), self.assertRaises(Refus):
                configurer_pieces(self.liste, autre, [choix(cle, 20)])
        profil = configurer_pieces(self.liste, autorise, [choix(self.un, 20)])
        api = Mock(return_value=UN)
        with self.assertRaises(Refus):
            commande_piece(api, dict(profil, serveur=autre["serveur"]), intention("VolumeSalon", "20"))
        self.assertEqual(api.call_args_list, [lire(UN)])

    def test_maximum_100_par_sortie_sans_hausse_du_plafond_initial(self):
        for cles, attendus in (([self.un], [5, 100, 15]), (["pc", self.deux], [100, 15, 100]),
                               ([self.un, self.deux, "pc"], [100, 100, 100])):
            with self.subTest(cles=cles):
                foyer = dict(AVEC_PC, sorties_100=cles)
                fiches = inventaire(self.liste, foyer)["enceintes"]
                self.assertEqual([f["maximum"] for f in fiches], attendus)
                pieces = [dict(zone=zone, cle=cle) for zone, cle in
                          (("Salon", self.un), ("Cuisine", self.deux), ("Bureau", "pc"))]
                profil = configurer_pieces(self.liste, foyer, pieces)
                self.assertEqual([p["plafond"] for p in resume_pieces(profil)], [5, 5, 5])

    def test_reglage_et_commande_jusqua_100_sur_chaque_sortie_autorisee(self):
        foyer = dict(AVEC_PC, sorties_100=[self.un, self.deux, "pc"])
        zones = [("Salon", self.un, UN), ("Cuisine", self.deux, DEUX), ("Bureau", "pc", ACTIF)]
        for plafond in (1, 37, 99, 100):
            profil = configurer_pieces(self.liste, foyer, [choix(c, plafond, z) for z, c, _ in zones])
            for zone, cle, joueur in zones:
                with self.subTest(plafond=plafond, cle=cle):
                    api = Mock(side_effect=[joueur, None])
                    commande_pieces(api, profil, intention("VolumeSalon", str(plafond)), [zone])
                    self.assertEqual(api.call_args_list, [lire(joueur), call("players/cmd/volume_set",
                                     player_id=joueur["player_id"], volume_level=plafond)])
                    api = Mock()
                    with self.assertRaises(Refus):
                        commande_pieces(api, profil, intention("VolumeSalon", str(plafond + 1)), [zone])
                    api.assert_not_called()
        for cle in foyer["sorties_100"]:
            for plafond in (0, 101, True, "100", 100.0):
                with self.subTest(cle=cle, plafond=plafond), self.assertRaises(Refus):
                    configurer_pieces(self.liste, foyer, [choix(cle, plafond)])

    def test_sorties_100_ne_peuvent_pas_etre_ajoutees_par_une_requete(self):
        foyer = dict(AVEC_PC, sorties_100=[self.un])
        for cle, maximum in (("pc", 5), (self.deux, 15)):
            with self.subTest(cle=cle):
                with self.assertRaises(Refus):
                    configurer_pieces(self.liste, foyer, [dict(choix(cle, 100), sorties_100=[cle])])
                profil = configurer_pieces(self.liste, foyer, [dict(choix(cle, maximum), sorties_100=[cle])])
                self.assertEqual(profil["sorties_100"], [self.un])
                api = Mock()
                demande = dict(intention("VolumeSalon", "100"), sorties_100=[cle], plafond=100)
                with self.assertRaises(Refus):
                    commande_piece(api, profil, demande)
                api.assert_not_called()
        with self.assertRaises(Refus):
            configurer_pieces(self.liste, dict(PROFIL, sorties_100=["pc"]), [choix("pc", 100)])

    def test_sorties_100_mal_formees_ou_revoquees_ne_permettent_pas_de_commande(self):
        for cle in (self.un, "pc"):
            autorise = dict(AVEC_PC, sorties_100=[cle])
            profil = configurer_pieces(self.liste, autorise, [choix(cle, 100)])
            for champ in (None, True, cle, {cle: True}, [], [None], [[cle]], [self.deux]):
                with self.subTest(cle=cle, champ=champ):
                    with self.assertRaises(Refus):
                        configurer_pieces(self.liste, dict(AVEC_PC, sorties_100=champ), [choix(cle, 100)])
                    api = Mock()
                    with self.assertRaises(Refus):
                        commande_piece(api, dict(profil, sorties_100=champ), intention("VolumeSalon", "100"))
                    api.assert_not_called()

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
        for pieces in (None, {}, [None], [choix(self.un, 5, "")], [choix(self.un, 5, None)],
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

    def test_creation_renommage_et_suppression_jusqua_la_derniere_piece(self):
        self.assertEqual(resume_pieces(PROFIL), [])
        self.assertEqual(resume_pieces(AVEC_PC)[0]["zone"], "Salon")
        for zone in ("Cuisine", "Chambre 2", "Salle d'eau", "Séjour"):
            profil = configurer_pieces(self.liste, AVEC_PC, [choix("pc", 3, zone)])
            self.assertEqual(resume_pieces(profil), [dict(choix("pc", 3, zone), nom="Ce PC")])
            api = Mock(side_effect=[ACTIF, None])
            commande_pieces(api, profil, intention("VolumeSalon", "3"), [zone])
            self.assertEqual(api.call_args_list[-1], call("players/cmd/volume_set", player_id=PC, volume_level=3))
        vide = configurer_pieces(self.liste, profil, [])
        self.assertEqual(resume_pieces(vide), [])
        self.assertEqual(vide["natif"], NATIF)
        api = Mock()
        with self.assertRaises(Refus):
            commande_piece(api, vide, intention("PauseSalon"))
        with self.assertRaises(Refus):
            commande_pieces(api, vide, intention("PauseSalon"), ["Séjour"])
        api.assert_not_called()

    def test_noms_et_doublons_apres_normalisation(self):
        self.assertEqual(nom_piece("  Se\u0301jour   d’Alex  "), "Séjour d'Alex")
        self.assertEqual(cle_nom("Salle-d’Eau"), cle_nom("salle D eau"))
        self.assertEqual(cle_nom("Cœur"), cle_nom("COEUR"))
        for nom in ("", " —", "123", "A"*49, "Pièce\n2", "<salon>", "Pièce & bureau", "'Bureau",
                    "Bureau-", "Salle/d'eau", "🙂", "Аtelier", 42, [], None):
            with self.subTest(nom=nom), self.assertRaises(Refus):
                nom_piece(nom)
        for zone in ("Séjour", "SEJOUR", "séjour  "):
            with self.assertRaises(Refus):
                configurer_pieces(self.liste, PROFIL, [choix(self.un, 2, zone), choix(self.deux, 4, "Sejour")])

    def test_aucun_nombre_de_pieces_fixe_et_ordre_conserve(self):
        service = Mock(return_value=[enceinte(str(i)) for i in range(120)])
        fiches = inventaire(service, PROFIL)["enceintes"][1:]
        choix_foyer = [choix(e["cle"], 5, f"Chambre {i}") for i, e in enumerate(fiches)]
        profil = configurer_pieces(service, PROFIL, choix_foyer)
        self.assertEqual([p["zone"] for p in resume_pieces(profil)], [p["zone"] for p in choix_foyer])
        self.assertEqual(len(profil["pieces"]), 120)

    def test_conserver_une_piece_eteinte_sans_la_modifier_ni_la_reaffecter(self):
        ancien = self.profil["pieces"]["Salon"]
        nouvelle = choix(self.deux, 7, "Terrasse")
        for joueurs in ([DEUX], [dict(UN, available=False), DEUX]):
            api = Mock(return_value=joueurs)
            modifie = configurer_pieces(api, self.profil, [choix(self.un, 4), nouvelle])
            self.assertEqual(modifie["pieces"]["Salon"], ancien)
            for invalide in (choix(self.un, 6), choix(self.un, 4, "Autre")):
                with self.assertRaises(Refus):
                    configurer_pieces(api, self.profil, [invalide, nouvelle])
            self.assertEqual(list(configurer_pieces(api, self.profil, [nouvelle])["pieces"]), ["Terrasse"])
        doublon = dict(DEUX, device_info=UN["device_info"])
        api = Mock(return_value=[doublon])
        cle = inventaire(api, PROFIL)["enceintes"][1]["cle"]
        with self.assertRaisesRegex(Refus, "même enceinte"):
            configurer_pieces(api, self.profil, [choix(self.un, 4), choix(cle, 5, "Autre")])

    def test_sortie_pc_apparait_encore_dans_ma_apres_arret_du_relais(self):
        profil = configurer_pieces(self.liste, AVEC_PC, [choix("pc", 4)])
        self.sortie.side_effect = ErreurPC("Le lecteur vient de s’arrêter.")
        api = Mock(return_value=[ACTIF, DEUX])
        nouveau = configurer_pieces(api, profil, [choix("pc", 4), choix(self.deux, 5, "Terrasse")])
        self.assertEqual(nouveau["pieces"]["Salon"], profil["pieces"]["Salon"])
        with self.assertRaises(Refus):
            configurer_pieces(api, profil, [choix("pc", 5), choix(self.deux, 5, "Terrasse")])

    def test_diffusion_parallele_recherche_et_selection_uniques_sorties_verifiees(self):
        source = {"tracks": [morceau()]}
        cle, _ = next(resultats_qobuz(Mock(return_value=source), QOBUZ, "track", "Chanson"))
        profil = configurer_pieces(self.liste, AVEC_PC,
                                   [choix(self.un, 5, "Salle"), choix(self.deux, 5, "Chambre"),
                                    choix("pc", 4, "Bureau")])
        # Une écriture séquentielle bloque sur la barrière et fait échouer le test.
        barriere = threading.Barrier(3, timeout=3)
        joueurs = {p["player_id"]: p for p in (UN, DEUX, ACTIF)}

        def repondre(action, **args):
            if action == "players/get":
                return joueurs[args["player_id"]]
            if action == "music/search":
                return source
            self.assertEqual(action, "player_queues/play_media")
            barriere.wait()

        api = Mock(side_effect=repondre)
        zones = ["Chambre", "Salle", "Bureau"]
        msg = commande_pieces(api, profil, intention("TitreSalon", "Chanson"), zones, selection=cle)
        self.assertIn("3 pièces", msg)
        avant = [lire(DEUX), lire(UN), lire(ACTIF)]
        recherche = call("music/search", search_query="Chanson", media_types=["track"], providers=[QOBUZ], limit=8)
        self.assertEqual(api.call_args_list[:7], avant + [recherche] + avant)
        self.assertCountEqual([c.kwargs["queue_id"] for c in api.call_args_list[7:]], list(joueurs))
        for ordre in api.call_args_list[7:]:
            self.assertEqual(ordre.kwargs["option"], "replace")
            self.assertEqual(ordre.kwargs["media"], morceau()["uri"])
        self.assertEqual(self.sortie.call_args_list, [call(NATIF), call(NATIF)])

    def test_refus_multi_avant_toute_ecriture_si_une_piece_n_est_plus_fiable(self):
        zones = ["Cuisine", "Salon"]
        cmd = intention("TitreSalon", "Chanson")
        for delta in (dict(volume_level=5), dict(volume_level=None), dict(available=False),
                      dict(active_group="groupe"), dict(device_info=DEUX["device_info"])):
            api = Mock(side_effect=[DEUX, UN, {"tracks":[morceau()]}, DEUX, dict(UN, **delta)])
            with self.assertRaisesRegex(Refus, "Salon"):
                commande_pieces(api, self.profil, cmd, zones)
            self.assertEqual(api.call_count, 5)
        for selection in ("Salon", [], ["Salon", "Salon"], ["Salon", "Inconnue"], [None], {}):
            api = Mock()
            with self.assertRaises(Refus):
                commande_pieces(api, self.profil, cmd, selection)
            api.assert_not_called()
        for nom in ("MonterSalon", "BaisserCuisine", "VolumeSalon", "TransfererSalon", "Erreur"):
            with self.assertRaises(Refus):
                commande_pieces(api, self.profil, intention(nom), zones)
            api.assert_not_called()

    def test_requetes_ma_independantes_sur_la_meme_echeance(self):
        barriere = threading.Barrier(2, timeout=3)
        trafic = []

        class Connexion:
            def __init__(self, hote, port, timeout):
                self.delai = timeout
                self.fermee = False
                trafic.append(self)

            def request(self, methode, chemin, corps, entetes):
                self.appel = json.loads(corps)

            def getresponse(self):
                if self.appel["command"] == "players/get":
                    joueur = UN if self.appel["args"]["player_id"] == UN["player_id"] else DEUX
                    corps = json.dumps(joueur).encode()
                else:
                    barriere.wait()
                    corps = b""
                retour = Mock(status=200)
                retour.read.return_value = corps
                return retour

            def close(self):
                self.fermee = True

        with patch("connexion_pc.HTTPConnection", Connexion), patch("connexion_pc.time.monotonic",
                side_effect=[100, 101, 102, 103, 104]):
            service = MusicAssistant("192.168.10.8", "jeton-fictif", delai=10)
            commande_pieces(service, self.profil, intention("PauseSalon"), ["Salon", "Cuisine"])
        self.assertEqual(len(trafic), 4)
        self.assertCountEqual([c.delai for c in trafic], [9, 8, 7, 6])
        self.assertTrue(all(c.fermee for c in trafic))
        self.assertEqual(len({c.appel["message_id"] for c in trafic}), 4)
        self.assertCountEqual([c.appel["args"]["queue_id"] for c in trafic[2:]],
                              [UN["player_id"], DEUX["player_id"]])

    def test_rapport_partiel_sans_double_envoi_et_arret_des_sorties_saines(self):
        zones = ["Salon", "Cuisine"]
        api = Mock(side_effect=[UN, DEUX, {"tracks":[morceau()]}, UN, DEUX, None, ErreurPC("Interruption")])
        with self.assertRaisesRegex(Refus, "1 sur 2"):
            commande_pieces(api, self.profil, intention("TitreSalon", "Chanson"), zones)
        self.assertEqual(api.call_count, 7)
        for action, ordre in (("Pause", "pause"), ("Arreter", "stop")):
            for panne in (ErreurPC("Indisponible"), dict(UN, active_group="groupe")):
                api = Mock(side_effect=[panne, dict(DEUX, volume_level=None), None])
                with self.assertRaisesRegex(Refus, "1 sur 2.*Salon"):
                    commande_pieces(api, self.profil, intention(action+"Salon"), zones)
                self.assertEqual(api.call_args_list, [lire(UN), lire(DEUX),
                                  call("player_queues/"+ordre, queue_id=DEUX["player_id"])])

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
