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
                             dict(available=False), dict(items=1), dict(items=False), dict(items=None),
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
