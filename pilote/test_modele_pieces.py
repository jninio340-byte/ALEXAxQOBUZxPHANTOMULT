"""Génération locale et synchronisation ASK simulée, sans identifiant réel."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import assistant_alexa as app
from lambda_function import Refus
from modele_pieces import MAX_PIECES_ALEXA, decoder, exemple, generer, resoudre, zones_actives
from test_assistant_alexa import AUTRE, ETAG, MODELE, SERVICE, SKILL, VIDE, modele, statut


def profil(*zones):
    pieces = {zone: dict(nom="Appareil de test", cle=f"{i:064x}", plafond=5,
                         lecteur=f"lecteur-prive-{i}") for i, zone in enumerate(zones)}
    return dict(pieces=pieces, serveur="serveur-prive", jeton="acces-prive", skill=SKILL)


def intentions(zones):
    return generer(zones)["interactionModel"]["languageModel"]["intents"]


class TestModele(unittest.TestCase):
    def test_question_de_suite_et_empreinte_du_dialogue(self):
        modele = generer(["Salon", "Bureau"])["interactionModel"]
        normalise = app._normaliser(modele)
        self.assertIsNotNone(normalise)
        choix = next(i for i in modele["languageModel"]["intents"] if i["name"] == "ChoisirPiece")
        self.assertTrue({"{zone}", "au {zone}", "joue au {zone}"}.issubset(choix["samples"]))
        self.assertEqual(decoder({"name":"ChoisirPiece", "slots":{"zone":{"value":"bureau"}}},
                                 ["Bureau"])["action"], "Choisir")
        for valeur in ("", "maison", "ici", "partout"):
            with self.assertRaises(Refus):
                decoder({"name":"ChoisirPiece", "slots":{"zone":{"value":valeur}}}, ["Bureau"])
        self.assertNotEqual(normalise, app._normaliser({"languageModel": modele["languageModel"]}))
        copie = deepcopy(modele)
        copie["prompts"][0]["variations"][0]["value"] = "Question personnalisée"
        self.assertIsNone(app._normaliser(copie))
        copie = deepcopy(modele)
        copie["dialog"]["delegationStrategy"] = "ALWAYS"
        self.assertIsNone(app._normaliser(copie))

    def test_exemples_du_bureau_dans_les_phrases_du_modele(self):
        zones = ["Salon", "Cuisine", "Bureau", "Entrée", "Chambre 2", "Terrasse", "Atelier",
                 "La mezzanine", "Lecture", "Salle à manger", "Séjour", "Les combles"]
        modele = intentions(zones)
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Lecture de fichier")):
            for zone in zones:
                texte = exemple(zone)
                candidats = [i for i in modele if texte in
                             (s.replace("{recherche}", "get lucky") for s in i["samples"])]
                self.assertEqual(len(candidats), 1, texte)
                self.assertEqual(resoudre(candidats[0], zones)[1], zone)
            self.assertEqual(exemple("Bureau"), "joue au bureau le titre get lucky")

    def test_action_et_zone_retrouvees_sans_faire_confiance_aux_slots(self):
        zones = ["Salon", "Cuisine", "Chambre 2", "Bureau", "Entrée", "Terrasse", "L'atelier créatif"]
        modele = intentions(zones)
        phrases = {phrase: i for i in modele for phrase in i["samples"]}
        self.assertEqual(len(phrases), sum(len(i["samples"]) for i in modele))
        exemples = {
            "joue au salon le titre {recherche}": ("TitreSalon", "Salon"),
            "pause dans la cuisine": ("PauseSalon", "Cuisine"),
            "joue dans la chambre deux l'album {recherche}": ("AlbumSalon", "Chambre 2"),
            "mets dans la pièce l'atelier créatif la playlist {recherche}": ("PlaylistSalon", "L'atelier créatif"),
        }
        for phrase, attendu in exemples.items():
            with self.subTest(phrase=phrase):
                exemple = phrases[phrase]
                slots = {s["name"]: {"value": "fictif"} for s in exemple.get("slots", [])}
                commande, zone = resoudre(dict(name=exemple["name"], slots=slots, zone="autre"), zones[::-1])
                self.assertEqual((commande["name"], zone), attendu)
                self.assertEqual(commande["slots"], slots)
        for phrase, action, zone, valeur in (
            ("baisse le son au {zone}", "Baisser", "Bureau", ""),
            ("règle le volume de l {zone} à {niveau}", "Volume", "Entrée", "4"),
            ("arrête la musique sur la {zone}", "Arreter", "Terrasse", ""),
        ):
            slots = {"zone": {"value": zone}}
            if valeur:
                slots["niveau"] = {"value": valeur}
            reponse = decoder({"name": phrases[phrase]["name"], "slots": slots}, zones)
            self.assertEqual((reponse["action"], reponse["zone"], reponse["valeur"]), (action, zone, valeur))
        for nom in ("TitreSalon", "VolumeCuisine", "ReprendreCuisine"):
            self.assertEqual(resoudre({"name": nom}, zones)[1], "Salon" if nom.endswith("Salon") else "Cuisine")

    def test_limites_du_modele_et_noms_stables(self):
        zones = [f"Chambre {i+1}" for i in range(MAX_PIECES_ALEXA)]
        courant = intentions(zones)
        self.assertLessEqual(len(courant), 250)
        self.assertLessEqual(len(json.dumps(generer(zones), ensure_ascii=False).encode()), 1_500_000)
        self.assertEqual(len({i["name"].casefold() for i in courant}), len(courant))
        for i in courant:
            if i["name"].startswith("AMAZON."):
                continue
            self.assertRegex(i["name"], r"^[A-Za-z_]+$")
            for phrase in i["samples"]:
                self.assertNotRegex(phrase, r"\d")
                if "{recherche}" in phrase:
                    self.assertTrue(phrase.endswith(" {recherche}"))
                    attendu = {"name": "recherche", "type": "AMAZON.SearchQuery"}
                    if i["name"] == "MusiqueIci":
                        attendu["samples"] = ["{recherche}", "joue {recherche}", "mets {recherche}"]
                    self.assertEqual(i["slots"], [attendu])
        self.assertEqual(app._normaliser(generer(zones)["interactionModel"]),
                         app._normaliser(generer(zones[::-1])["interactionModel"]))
        with self.assertRaisesRegex(Refus, "20 pièces"):
            generer(zones + ["Salon"])

    def test_refus_ambiguites_et_anciennes_commandes(self):
        for zones in ([], None, [" "], ["Entrée", "entree"], ["Chambre 1", "Chambre un"],
                      ["  Salon"], ["{recherche}"], ["Bureau", "Le bureau"]):
            with self.subTest(zones=zones), self.assertRaises(Refus):
                generer(zones)
        ancien = next(i for i in intentions(["Bureau"]) if i["name"].startswith("Titre"))
        for intention in (None, ancien, {"name": "PauseSalon"}, {"name": "TransfererCuisine"}):
            with self.assertRaises(Refus):
                resoudre(intention, ["Chambre", "Cuisine"])
        self.assertEqual(zones_actives(profil("Cuisine", "Chambre", "Salon")), ["Cuisine", "Salon"])
        self.assertEqual(zones_actives(dict(profil(), lecteur="lecteur-test")), [])
        self.assertEqual(zones_actives({"lecteur": "historique"}), ["Salon"])


class TestSynchronisation(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Commande réelle")))
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(app, "dossier_pc", return_value=self.racine))
        self.enterContext(patch.object(app, "profil_present", return_value=True))
        self.sauver = self.enterContext(patch.object(app, "enregistrer_profil"))
        self.enterContext(patch.object(app.time, "sleep"))
        self.doc = {"apis": {"custom": {"endpoint": SERVICE}},
                    "publishingInformation": {"locales": {"fr-FR": {"name": "Studio Maison"}}}}
        self.manifeste = self.enterContext(patch.object(app, "manifeste", return_value=(self.doc, ETAG)))
        self.ask = self.enterContext(patch.object(app, "ask", side_effect=self.amazon))
        self.zones = ["Bureau", "Chambre"]
        self.profil = profil("Bureau", "Chambre", "Piscine")
        self.distant = MODELE
        self.versions = []
        self.compilation = "SUCCEEDED"
        self.interruption = False
        self.reparer = False
        self.etag = ETAG
        self.conflit = False

    def amazon(self, skill, action, *options):
        self.assertEqual(skill, SKILL)
        if action == "get-interaction-model":
            return modele(self.distant, self.etag)
        if action == "set-interaction-model":
            self.assertEqual(options[options.index("--if-match")+1], ETAG)
            fichier = Path(options[options.index("--interaction-model")+1].removeprefix("file:"))
            self.assertEqual(fichier.parent, self.racine)
            texte = fichier.read_text(encoding="utf-8")
            envoi = json.loads(texte)["interactionModel"]
            trace = self.sauver.call_args.args[0]["tentative_alexa"]
            self.assertEqual(trace["skill"], skill)
            self.assertEqual(trace["empreinte"], app._empreinte(app._normaliser(envoi)))
            for sensible in ("serveur-prive", "acces-prive", "lecteur-prive", SKILL, "piscine"):
                self.assertNotIn(sensible, texte)
            if self.conflit:
                raise app.ErreurPC("Information privée")
            self.distant = envoi
            self.versions.append(self.distant)
            if self.interruption:
                raise TimeoutError("Réponse de la compilation perdue")
            if self.reparer:
                self.compilation = "SUCCEEDED"
            return {"statusCode": 202}
        if action == "get-skill-status":
            return statut(self.compilation)
        if action == "profile-nlu":
            exemple = options[options.index("--utterance")+1]
            i = next(i for i in self.distant["languageModel"]["intents"] if exemple in i["samples"])
            return {"body": {"selectedIntent": i}}
        if action in ("set-skill-enablement", "get-skill-enablement-status"):
            return {"statusCode": 204}
        self.fail(f"Opération inattendue {action}")

    def test_synchroniser_une_selection_puis_renommer(self):
        resultat = app.synchroniser(self.profil, self.zones)
        self.assertTrue(resultat["ok"], resultat)
        self.assertEqual(self.versions, [generer(self.zones)["interactionModel"]])
        self.assertEqual(self.sauver.call_count, 2)
        self.sauver.assert_called_with(self.profil)
        self.assertNotIn("tentative_alexa", self.profil)
        self.assertEqual(zones_actives(self.profil), self.zones)
        self.assertTrue(app.synchroniser(self.profil, self.zones[::-1])["ok"])
        self.assertEqual(len(self.versions), 1)
        self.profil["pieces"]["Mezzanine"] = self.profil["pieces"].pop("Chambre")
        self.assertEqual(zones_actives(self.profil), ["Bureau"])
        self.assertTrue(app.synchroniser(self.profil, ["Bureau", "Mezzanine"])["ok"])
        self.assertEqual(len(self.versions), 2)
        self.assertEqual(list(self.racine.iterdir()), [])
        self.assertEqual(zones_actives(dict(self.profil, skill=AUTRE)), [])
        self.profil["serveur"] = "nouveau-serveur"
        self.assertEqual(zones_actives(self.profil), [])
        self.profil.pop("zones_alexa")
        self.assertTrue(app.synchroniser(self.profil, ["Bureau"])["ok"])
        self.assertEqual(zones_actives(self.profil), ["Bureau"])

    def test_brouillon_vierge_et_absence_de_statut(self):
        self.distant = VIDE
        self.compilation = None
        self.assertTrue(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertIn("profile-nlu", [c.args[1] for c in self.ask.call_args_list])

    def test_brouillon_associe_deja_actif_sans_reactivation(self):
        self.assertTrue(app.synchroniser(self.profil, self.zones)["ok"])
        self.profil["compte"] = "compte-fictif"
        self.ask.reset_mock()
        self.assertTrue(app.synchroniser(self.profil, self.zones)["ok"])
        actions = [c.args[1] for c in self.ask.call_args_list]
        self.assertIn("get-skill-enablement-status", actions)
        self.assertNotIn("set-skill-enablement", actions)
        self.assertNotIn("set-interaction-model", actions)

    def test_pas_de_modification_sans_preuve_et_sans_etag(self):
        for distant in (dict(MODELE, prompts=[{}]), dict(MODELE, extension={"user": 1}),
                        generer(["Terrasse"])["interactionModel"], deepcopy(MODELE)):
            self.distant = distant
            if distant == MODELE:
                self.distant["languageModel"]["intents"][5]["samples"].append("commande personnelle")
            self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.distant = MODELE
        for etag in (None, "*", " ", 3):
            self.etag = etag
            self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertEqual(self.versions, [])
        self.sauver.assert_not_called()

    def test_erreurs_compilation_et_conflit_conservent_le_profil(self):
        original = deepcopy(self.profil)
        self.conflit = True
        r = app.synchroniser(self.profil, self.zones)
        self.assertNotIn("privée", r["message"])
        self.assertFalse(r["ok"])
        self.conflit = False
        self.compilation = "FAILED"
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertEqual({k:v for k,v in self.profil.items() if k != "tentative_alexa"}, original)
        self.assertEqual(self.sauver.call_count, 2)
        self.assertEqual(zones_actives(self.profil), [])
        self.assertEqual(list(self.racine.iterdir()), [])

    def test_renommage_apres_echec_reconnait_le_brouillon_sans_activer_la_tentative(self):
        self.assertTrue(app.synchroniser(self.profil, ["Bureau"])["ok"])
        self.compilation = "FAILED"
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertEqual(zones_actives(self.profil), ["Bureau"])
        # L’application peut avoir redémarré depuis l’échec.
        profil_repris = deepcopy(self.sauver.call_args.args[0])
        profil_repris["pieces"]["Étage"] = profil_repris["pieces"].pop("Chambre")
        self.compilation = "SUCCEEDED"
        self.assertTrue(app.synchroniser(profil_repris, ["Étage"])["ok"])
        self.assertNotIn("tentative_alexa", profil_repris)
        self.assertEqual(zones_actives(profil_repris), ["Étage"])
        self.assertEqual(len(self.versions), 3)

    def test_reessai_identique_relance_la_compilation_echouee(self):
        self.compilation = "FAILED"
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.reparer = True
        self.assertTrue(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertEqual(len(self.versions), 2)
        self.assertEqual(self.versions[0], self.versions[1])
        self.assertEqual(zones_actives(self.profil), self.zones)
        self.assertNotIn("tentative_alexa", self.sauver.call_args.args[0])

    def test_reprise_apres_envoi_interrompu_et_nouvel_envoi_non_recu(self):
        self.interruption = True
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertEqual(set(self.profil["tentative_alexa"]), {"skill", "empreinte"})
        self.assertEqual(zones_actives(self.profil), [])
        self.interruption = False
        self.conflit = True
        self.assertFalse(app.synchroniser(self.profil, ["Bureau"])["ok"])
        self.conflit = False
        self.assertTrue(app.synchroniser(self.profil, ["Chambre"])["ok"])
        self.assertEqual(zones_actives(self.profil), ["Chambre"])
        self.assertEqual(len(self.versions), 2)

    def test_tentative_d_une_autre_skill_ou_modele_modifie_interdits(self):
        self.interruption = True
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.interruption = False
        self.sauver.reset_mock()
        self.profil["tentative_alexa"]["skill"] = AUTRE
        self.assertFalse(app.synchroniser(self.profil, ["Bureau"])["ok"])
        self.profil["tentative_alexa"]["skill"] = SKILL
        self.distant["languageModel"]["intents"][5]["samples"].append("commande personnelle")
        self.assertFalse(app.synchroniser(self.profil, ["Bureau"])["ok"])
        self.sauver.assert_not_called()
        self.assertEqual(len(self.versions), 1)

    def test_echec_dpapi_bloque_l_import(self):
        self.sauver.side_effect = app.ErreurPC("Échec du profil")
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.assertNotIn("tentative_alexa", self.profil)
        self.assertEqual(self.versions, [])

    def test_refus_initial_sans_communication_avec_amazon(self):
        for zones in ([], ["Bureau", "Salon"], None, ["Bureau"] * 21):
            self.assertFalse(app.synchroniser(self.profil, zones)["ok"])
        self.profil["temporaire"] = SERVICE
        self.assertFalse(app.synchroniser(self.profil, self.zones)["ok"])
        self.manifeste.assert_not_called()
        self.ask.assert_not_called()
        self.sauver.assert_not_called()
