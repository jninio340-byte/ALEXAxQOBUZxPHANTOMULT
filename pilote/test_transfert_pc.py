"""Transferts simulés, sans requête réseau ni action sur un lecteur réel."""
from copy import deepcopy
import unittest
from unittest.mock import Mock, call, patch

from connexion_pc import ErreurPC
from lambda_function import Refus
from pieces_pc import configurer_pieces, inventaire
from test_controle_pc import morceau
from test_pieces_pc import ACTIF, AVEC_PC, DEUX, NATIF, PROFIL, UN, choix
from transfert_pc import transferer


class Transfert(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.verifier_pc = self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.service = Mock(side_effect=self.ma)
        self.initialiser()

    def initialiser(self, premier=UN, second=DEUX):
        self.joueurs = [dict(deepcopy(premier), playback_state="playing"),
                        dict(deepcopy(second), playback_state="idle")]
        self.origine, self.cible = [j["player_id"] for j in self.joueurs]
        self.ordres = []
        self.apres_lot = lambda: None
        self.erreur = None
        self.items = [dict(queue_id=self.origine, queue_item_id=f"item-{i}", media_item=morceau())
                      for i in range(3)]
        self.source = dict(queue_id=self.origine, available=True, active=True, state="playing",
                           current_index=1, items=3, current_item=deepcopy(self.items[1]))
        self.destination = dict(queue_id=self.cible, available=True, active=False, state="idle",
                                items=0, current_item=None, next_item=None)
        base = AVEC_PC if ACTIF in (premier, second) else PROFIL
        par_nom = {e["nom"]: e["cle"] for e in inventaire(self.service, base)["enceintes"]}
        self.profil = configurer_pieces(self.service, base, [
            choix(par_nom[premier.get("display_name", "Ce PC")], 4, "Séjour"),
            choix(par_nom[second.get("display_name", "Ce PC")], 5, "Bureau")])
        self.service.reset_mock()
        self.verifier_pc.reset_mock()

    def ma(self, commande, **args):
        if commande == "players/all":
            return self.joueurs
        if commande == "player_queues/get":
            return self.source if args["queue_id"] == self.origine else self.destination
        if commande == "player_queues/items":
            self.assertEqual(args["queue_id"], self.origine)
            debut = args["offset"]
            lot = deepcopy(self.items[debut:debut + args["limit"]])
            self.apres_lot()
            return lot
        self.ordres.append(call(commande, **args))
        if self.erreur:
            raise self.erreur

    def lancer(self):
        return transferer(self.service, self.profil, "Séjour", "Bureau")

    def refuser(self):
        with self.assertRaises(Refus):
            self.lancer()
        self.assertFalse(self.ordres)

    def ancienne_file(self, etat, active=True):
        self.joueurs[1]["playback_state"] = etat
        self.destination.update(state=etat, active=active, items=26, current_index=0,
                                current_item=dict(queue_id=self.cible, queue_item_id="ancien-0"),
                                next_item=dict(queue_id=self.cible, queue_item_id="ancien-1"))

    def test_un_ordre_natif_sans_arret_ni_relance(self):
        for premier, second in [(UN, DEUX), (DEUX, UN), (ACTIF, DEUX), (UN, ACTIF)]:
            with self.subTest(depart=premier["provider"], arrivee=second["provider"]):
                self.initialiser(premier, second)
                self.assertIn("Séjour vers Bureau", self.lancer())
                self.assertEqual(self.ordres, [call("player_queues/transfer",
                    source_queue_id=self.origine, target_queue_id=self.cible)])
                if ACTIF in (premier, second):
                    self.assertEqual(self.verifier_pc.call_args_list, [call(NATIF), call(NATIF)])
                else:
                    self.verifier_pc.assert_not_called()

    def test_remplacement_natif_d_une_file_au_repos_ou_en_pause_sans_effacement_prealable(self):
        for etat, active in (("idle", False), ("idle", True), ("paused", True)):
            with self.subTest(etat=etat, active=active):
                self.initialiser(ACTIF, DEUX)
                self.ancienne_file(etat, active)
                avant = deepcopy((self.source, self.items))
                self.lancer()
                self.assertEqual((self.source, self.items), avant)
                self.assertEqual(self.ordres, [call("player_queues/transfer",
                    source_queue_id=self.origine, target_queue_id=self.cible)])

    def test_remplacement_d_une_file_jamais_demarree(self):
        self.destination["items"] = 1
        self.lancer()
        self.assertEqual(self.ordres, [call("player_queues/transfer",
            source_queue_id=self.origine, target_queue_id=self.cible)])

    def test_destination_en_lecture_exige_une_autorisation_locale_explicite(self):
        self.ancienne_file("playing")
        self.refuser()
        for valeur in (False, 1, "true"):
            with self.subTest(valeur=valeur):
                self.profil["transfert_en_cours"] = valeur
                self.refuser()
        self.profil["transfert_en_cours"] = True
        self.lancer()
        self.assertEqual(self.ordres, [call("player_queues/transfer",
            source_queue_id=self.origine, target_queue_id=self.cible)])

    def test_destination_en_lecture_inactive_ou_non_locale_refusee_meme_avec_autorisation(self):
        for joueur, file in ((dict(active_source=None), {}), (dict(active_source="radio"), {}),
                             (dict(announcement_in_progress=True), {}), ({}, dict(overlay_enabled=True)),
                             ({}, dict(active=False)), ({}, dict(current_item=None)),
                             ({}, dict(state="paused")), ({}, dict(queue_id="autre"))):
            with self.subTest(joueur=joueur, file=file):
                self.initialiser()
                self.profil["transfert_en_cours"] = True
                self.ancienne_file("playing")
                self.joueurs[1].update(joueur)
                self.destination.update(file)
                self.refuser()

    def test_ancienne_file_incoherente_ou_occupee_par_une_annonce(self):
        for etat in ("idle", "paused"):
            for champs in (dict(items=-1), dict(items=0), dict(current_index=-1),
                           dict(current_index=26), dict(current_index=True), dict(overlay_enabled=True),
                           dict(state="paused" if etat == "idle" else "idle")):
                with self.subTest(etat=etat, champs=champs):
                    self.initialiser()
                    self.ancienne_file(etat)
                    self.destination.update(champs)
                    self.refuser()
            for piste in ("current_item", "next_item"):
                for champs in (dict(queue_id="autre"), dict(queue_item_id=""), dict(queue_item_id=None)):
                    with self.subTest(etat=etat, piste=piste, champs=champs):
                        self.initialiser()
                        self.ancienne_file(etat)
                        self.destination[piste].update(champs)
                        self.refuser()
            self.initialiser()
            self.ancienne_file(etat)
            self.joueurs[1]["announcement_in_progress"] = True
            self.refuser()

    def test_relecture_de_la_destination_meme_si_le_nombre_de_titres_est_inchange(self):
        for piste in ("current_item", "next_item"):
            with self.subTest(piste=piste):
                self.initialiser()
                self.ancienne_file("paused")
                self.apres_lot = lambda piste=piste: self.destination[piste].update(queue_item_id="autre-titre")
                self.refuser()
                self.assertEqual(self.destination["items"], 26)
                self.assertEqual(self.destination[piste]["queue_item_id"], "autre-titre")

    def test_aller_retour_entre_le_pc_et_une_enceinte_avec_ancienne_file(self):
        self.initialiser(ACTIF, DEUX)
        self.ancienne_file("paused")
        self.lancer()
        aller = call("player_queues/transfer", source_queue_id=self.origine, target_queue_id=self.cible)
        self.assertEqual(self.ordres, [aller])

        # Simuler le nouvel état de Music Assistant après le premier transfert.
        self.origine, self.cible = self.cible, self.origine
        self.joueurs.reverse()
        self.joueurs[0]["playback_state"] = "playing"
        self.joueurs[1]["playback_state"] = "idle"
        self.destination = dict(self.source, state="idle", active=False, next_item=deepcopy(self.items[2]))
        self.items = [dict(piste, queue_id=self.origine) for piste in self.items]
        self.source = dict(self.source, queue_id=self.origine, current_item=deepcopy(self.items[1]))
        transferer(self.service, self.profil, "Bureau", "Séjour")
        self.assertEqual(self.ordres, [aller, call("player_queues/transfer",
            source_queue_id=self.origine, target_queue_id=self.cible)])

    def test_les_noms_doivent_appartenir_au_foyer(self):
        for a, b in [("Séjour", "Séjour"), ("Salon", "Bureau"), ("Séjour", self.cible),
                     (None, "Bureau"), ("Séjour", ["Bureau"])]:
            with self.subTest(a=a, b=b), self.assertRaises(Refus):
                transferer(self.service, self.profil, a, b)
        self.profil["qobuz"] = "autre"
        self.refuser()
        self.service.assert_not_called()

    def test_etats_incompatibles_et_file_a_preserver(self):
        for attribut, changements in (
            ("source", (dict(state="paused"), dict(active=False), dict(ended=True), dict(items=0),
                        dict(current_index=4), dict(current_index=True), dict(current_item=None),
                        dict(is_dynamic=True), dict(overlay_enabled=True), dict(queue_id="autre"))),
            ("destination", (dict(state="playing"), dict(state="paused"), dict(state=None),
                             dict(available=False), dict(items=False), dict(items=None),
                             dict(current_item={}), dict(next_item={}), dict(queue_id="autre"))),
        ):
            for champs in changements:
                with self.subTest(file=attribut, champs=champs):
                    self.initialiser()
                    getattr(self, attribut).update(champs)
                    self.refuser()

    def test_volumes_identites_et_groupes(self):
        for i in (0, 1):
            for variante in (dict(available=False), dict(enabled=False), dict(volume_level=None),
                             dict(volume_level=True), dict(volume_level=5+i), dict(powered=False),
                             dict(device_info={"identifiers": {"uuid": "remplacement"}}),
                             dict(active_group="autre"), dict(synced_to="autre"),
                             dict(group_members=["autre"]), dict(active_source="radio"),
                             dict(playback_state="paused"), dict(announcement_in_progress=True)):
                with self.subTest(i=i, variante=variante):
                    self.initialiser()
                    self.joueurs[i].update(variante)
                    self.refuser()
        self.initialiser()
        self.joueurs[0]["active_source"] = None
        self.refuser()
        self.initialiser()
        self.joueurs.append(dict(UN, player_id="autre", synced_to=self.cible))
        self.refuser()

    def test_tous_les_titres_y_compris_les_pages_suivantes(self):
        for i in range(3, 54):
            self.items.append(dict(self.items[0], queue_item_id=f"item-{i}"))
        self.source["items"] = 54
        self.items[-1]["media_item"] = morceau(source="qobuz--autre")
        self.refuser()
        self.service.assert_any_call("player_queues/items", queue_id=self.origine, offset=50, limit=4)
        self.items.pop()
        self.refuser()
        for modification in (dict(queue_id="autre"), dict(queue_item_id="autre"),
                             dict(media_item=None), dict(available=False),
                             dict(streamdetails={"provider": "radio"})):
            self.initialiser()
            self.items[1].update(modification)
            self.refuser()
        self.initialiser()
        self.source["current_item"]["media_item"] = morceau(source="autre")
        self.refuser()

    def test_relecture_apres_controle_des_pistes(self):
        for changement in (lambda: self.source.update(current_index=2),
                           lambda: self.destination.update(items=1),
                           lambda: self.joueurs[0].update(active_group="nouveau"),
                           lambda: self.joueurs[1].update(volume_level=6),
                           lambda: self.joueurs[1].update(playback_state="playing")):
            self.initialiser()
            self.apres_lot = changement
            self.refuser()

    def test_echec_du_transfert_sans_repetition(self):
        self.erreur = ErreurPC("Détail technique fictif")
        with self.assertRaisesRegex(Refus, "non confirmé"):
            self.lancer()
        self.assertEqual(len(self.ordres), 1)
