"""Scénarios du pont Windows 1.2 sur un foyer simulé, sans réseau ni disque privé."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import alexa_pc
import bureau
from modele_pieces import generer
from test_bureau import IP, PROFIL, SOURCE, piste
from test_groupes_pc import GID, IDS, ZONES, groupe
from test_pieces_pc import UN, DEUX, choix, enceinte


class BureauDynamique(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        dossier = Path(self.enterContext(TemporaryDirectory()))
        (dossier / "lecteur.dpapi").touch()
        self.profil = dict(PROFIL, compte="b"*64)
        self.appareils = [UN.copy(), DEUX.copy(), enceinte("Trois")]
        self.groupe = groupe(display_name="Rez-de-chaussée")
        self.ecritures = []
        self.api = Mock(side_effect=self.service)
        for module in (bureau, alexa_pc):
            self.enterContext(patch.object(module, "charger_profil", side_effect=lambda: self.profil.copy()))
            self.enterContext(patch.object(module, "dossier_pc", return_value=dossier))
            self.enterContext(patch.object(module, "MusicAssistant", return_value=self.api))
        self.enterContext(patch.object(bureau, "enregistrer_profil", side_effect=self.profil.update))
        self.enterContext(patch.object(bureau, "relais_actif", return_value=False))
        self.enterContext(patch.object(bureau, "verrou", side_effect=lambda **_: nullcontext(True)))
        self.cles = [e["cle"] for e in self.appel("enceintes")["enceintes"] if e["cle"] != "pc"]

    def service(self, action, **args):
        if action == "providers":
            return [SOURCE]
        if action == "players/all":
            return [self.groupe] + self.appareils
        if action == "players/get":
            return next(p for p in self.appareils if p["player_id"] == args["player_id"])
        if action == "config/players/get_value":
            return {"dynamic_members": False, "group_members": IDS}[args["key"]]
        if action == "music/search":
            return {"tracks": [piste(1)]}
        if action == "player_queues/get":
            return {"queue_id": args["queue_id"]}
        self.ecritures.append((action, args))

    def appel(self, action, **params):
        reponse = bureau.repondre(json.dumps(dict(action=action, **params)).encode())
        for prive in (PROFIL["jeton"], PROFIL["serveur"], UN["player_id"], DEUX["player_id"], GID):
            self.assertNotIn(prive, json.dumps(reponse))
        return reponse

    def affecter(self, noms):
        pieces = [choix(cle, 5, nom) for cle, nom in zip(self.cles, noms)]
        retour = self.appel("pieces", pieces=pieces)
        self.assertTrue(retour["ok"], retour["message"])

    def test_import_puis_renommage_et_retrait_sans_lecteur_de_repli(self):
        self.api.reset_mock()
        r = self.appel("importer_zones", saisie='["Terrasse","Séjour","séjour"]')
        self.assertEqual(r["zones"], ZONES)
        self.api.assert_not_called()
        with patch.object(bureau, "importer_zones") as importer:
            for adresse in (None, "192.168.10.22"):
                self.assertFalse(self.appel("importer_zones", saisie="prive", par_jeton=True,
                                            adresse=adresse)["ok"])
            importer.assert_not_called()
        self.affecter(r["zones"])
        etat = self.appel("etat", piece="Salon", detecter=True)
        self.assertEqual((etat["piece"], etat["a_associer"], etat["zones_alexa"]), ("Séjour", 1, []))
        self.assertTrue(etat["lecteur"])
        self.affecter(["Bureau", "Terrasse", "Chambre"])
        self.assertEqual(self.appel("etat", detecter=True)["a_associer"], 0)
        self.assertFalse(self.appel("commande", intention="PauseSalon", zones=["Séjour"])["ok"])
        self.affecter([])
        etat = self.appel("etat")
        self.assertFalse(etat["automatique"] or etat["lecteur"] or etat["piece"])
        self.assertFalse(self.appel("demarrer")["ok"])
        self.assertFalse(self.appel("commande", intention="PauseSalon")["ok"])
        self.assertFalse(self.ecritures)

    def test_selection_puis_lecture_sur_les_deux_files_ou_sur_le_groupe(self):
        self.affecter(ZONES)
        recherche = dict(zones=ZONES, intention="TitreSalon", valeur="Nuage")
        cle = self.appel("rechercher", **recherche)["resultats"][0]["cle"]
        self.assertTrue(self.appel("choisir", cle=cle, **recherche)["ok"])
        self.assertCountEqual([e[1]["queue_id"] for e in self.ecritures], IDS)
        self.assertTrue(all(e[1]["media"] == piste(1)["uri"] for e in self.ecritures))
        self.ecritures.clear()
        etat = self.appel("etat", piece=ZONES[0], zones=ZONES, groupe=True)
        self.assertTrue(etat["lecteur"] and etat["groupe"])
        self.assertEqual(etat["nomGroupe"], "Rez-de-chaussée")
        self.assertTrue(self.appel("choisir", groupe=True, cle=cle, **recherche)["ok"])
        self.assertEqual([e[1]["queue_id"] for e in self.ecritures], [GID])
        self.groupe["group_members"] = IDS + ["autre"]
        self.assertFalse(self.appel("choisir", groupe=True, cle=cle, **recherche)["ok"])
        for zones in ([], 123, ["inconnue"], ["Séjour", "Séjour"], [["Séjour"]], ZONES):
            self.assertFalse(self.appel("commande", zones=zones, intention="VolumeSalon", valeur=3)["ok"])
        self.assertEqual(len(self.ecritures), 1)

    def test_intention_de_la_skill_compilee_puis_piece_retiree(self):
        self.affecter(["Bureau", "Terrasse"])
        self.profil.update(zones_alexa=["Bureau"], modele_alexa=dict(skill=PROFIL["skill"],
                           serveur=PROFIL["serveur"], empreinte="modele-fictif"))
        commandes = generer(["Bureau"])["interactionModel"]["languageModel"]["intents"]
        pause = next(i["name"] for i in commandes if i["name"].startswith("Pause"))
        demande = dict(skill=self.profil["skill"], compte=self.profil["compte"], type="IntentRequest",
                       intent=dict(name=pause, slots={"zone": {"value": "Terrasse"}}), zones=["Terrasse"])
        self.assertIn("bureau", alexa_pc.traiter(demande)["response"]["outputSpeech"]["text"].lower())
        self.assertEqual(self.ecritures, [("player_queues/pause", {"queue_id": IDS[0]})])
        self.affecter(["Atelier", "Terrasse"])
        self.assertFalse(self.appel("etat")["zones_alexa"])
        alexa_pc.traiter(demande)
        self.assertEqual(len(self.ecritures), 1)

    def test_synchronisation_sous_verrou_pour_les_pieces_enregistrees(self):
        self.affecter(["Bureau", "Cuisine"])
        with patch("assistant_alexa.synchroniser", return_value={"ok": True, "message": ""}) as synchro:
            with patch.object(bureau, "verrou", return_value=nullcontext(False)):
                self.assertFalse(self.appel("synchroniser", zones=["Bureau"])["ok"])
            synchro.assert_not_called()
            self.assertTrue(self.appel("synchroniser", zones=["Bureau"])["ok"])
            synchro.assert_called_once_with(self.profil, ["Bureau"])
            self.profil["temporaire"] = {"uri": "https://alexa.example.org/exemple"}
            self.assertFalse(self.appel("synchroniser", zones=["Bureau"])["ok"])
            synchro.assert_called_once()
