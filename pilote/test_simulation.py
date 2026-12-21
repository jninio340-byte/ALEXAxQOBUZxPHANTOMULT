"""Essais sans microphone, comptes, musique réelle ou accès au réseau."""
from contextlib import ExitStack
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import lambda_function as pilote
from simulation import Simulation


class TestSimulation(unittest.TestCase):
    def setUp(self):
        garde = ExitStack()
        self.addCleanup(garde.close)
        for cible in ("socket.socket.connect", "socket.getaddrinfo", "http.client.HTTPSConnection"):
            garde.enter_context(patch(cible, side_effect=AssertionError("Accès réseau inattendu")))
        self.sim = Simulation()

    def verifier_refus(self, phrase, extrait):
        avant = self.sim.run("")["rooms"]
        resultat = self.sim.run(phrase)
        self.assertFalse(resultat["ok"], phrase)
        self.assertIn(extrait, resultat["reply"])
        self.assertEqual(resultat["rooms"], avant)

    def test_etat_initial_isole_et_serialisable(self):
        with patch.object(pilote, "lambda_handler") as handler:
            etat = self.sim.run("")
            handler.assert_not_called()
        self.assertEqual(set(etat), {"phrase", "intent", "reply", "ok", "rooms"})
        self.assertEqual(etat["intent"], "")
        self.assertEqual(etat["reply"], "")
        self.assertTrue(etat["ok"])
        self.assertEqual(json.loads(json.dumps(etat)), etat)
        for nom, volume in (("Salon", 5), ("Cuisine", 7)):
            self.assertEqual(etat["rooms"][nom], {"state": "idle", "title": "", "volume": volume,
                                                  "cap": 15, "position": 0, "count": 0})
        autre = Simulation()
        self.sim.run("Monte le son au salon")
        self.assertEqual(etat, autre.run(""))
        etat["rooms"]["Salon"]["volume"] = 100
        self.assertEqual(self.sim.run("")["rooms"]["Salon"]["volume"], 7)

    def test_tous_les_exemples_du_modele_avec_et_sans_invocation(self):
        fichier = Path(__file__).with_name("fr-FR.json")
        modele = json.loads(fichier.read_text(encoding="utf-8"))["interactionModel"]["languageModel"]
        noms = set()
        for intention in modele["intents"]:
            nom = intention["name"]
            for exemple in intention["samples"]:
                noms.add(nom)
                phrase = exemple.format(recherche="La Bohème", niveau="9")
                for prefixe in ("", "Alexa, demande à studio maison de "):
                    with self.subTest(phrase=prefixe + phrase):
                        sim = Simulation()
                        salon = nom.endswith("Salon")
                        lieu = "au salon" if salon else "dans la cuisine"
                        autre = "dans la cuisine" if salon else "au salon"
                        if nom.startswith("Transferer"):
                            sim.run(f"Joue {autre} le titre Démo")
                        elif nom.startswith(("Pause", "Reprendre", "Suivant", "Precedent", "Arreter")):
                            sim.run(f"Joue {lieu} la playlist Démo")
                            if nom.startswith("Reprendre"):
                                sim.run(f"Pause {lieu}")
                            elif nom.startswith("Precedent"):
                                sim.run(f"Titre suivant {lieu}")
                        resultat = sim.run(prefixe + phrase)
                        self.assertEqual(resultat["intent"], nom)
                        self.assertTrue(resultat["ok"], resultat["reply"])
        self.assertEqual(noms, set(pilote.NAMES))

    def test_vrai_relais_sans_configuration_reelle(self):
        vrai_client = pilote.HomeAssistant
        with patch.object(pilote, "os", object()) as environnement, \
                patch.object(pilote, "lambda_handler", wraps=pilote.lambda_handler) as handler:
            resultat = self.sim.run("Alexa, joue au salon le titre La Bohème")
            handler.assert_called_once()
            evenement, contexte = handler.call_args.args
            self.assertIsNone(contexte)
            self.assertEqual(evenement["request"]["intent"]["name"], "TitreSalon")
            self.assertEqual(evenement["context"]["System"]["user"]["accessToken"], "simulation-fictive")
            self.assertEqual(resultat["reply"], "Lecture demandée au salon.")
            self.assertIs(pilote.os, environnement)
            self.assertIs(pilote.HomeAssistant, vrai_client)

    def test_restauration_meme_apres_exception(self):
        vrai_client, vrai_os = pilote.HomeAssistant, pilote.os
        with patch.object(pilote, "lambda_handler", side_effect=RuntimeError("Simulation")):
            with self.assertRaises(RuntimeError):
                self.sim.run("Monte le volume du salon")
        self.assertIs(pilote.os, vrai_os)
        self.assertIs(pilote.HomeAssistant, vrai_client)

    def test_formes_francaises_et_dialogue(self):
        for phrase, nom in (("Alexa, ouvre studio maison !", "LaunchRequest"),
                            ("Aide", "AMAZON.HelpIntent"), ("Annule", "AMAZON.CancelIntent"),
                            ("Alexa, stop", "AMAZON.StopIntent"),
                            ("Alexa, demande à studio maison d’augmenter le volume du salon", "MonterSalon")):
            resultat = self.sim.run(phrase)
            self.assertTrue(resultat["ok"])
            self.assertEqual(resultat["intent"], nom)
        phrase = "« ALEXA,  Studio maison, joue au salon l’artiste Élodie d’Avril. »"
        resultat = self.sim.run(phrase)
        self.assertEqual(resultat["phrase"], phrase)
        self.assertEqual(resultat["rooms"]["Salon"]["title"], "Élodie d’Avril · piste fictive 1")
        self.assertEqual(self.sim.run("transfere la musique dans la cuisine")["intent"], "TransfererCuisine")
        self.assertEqual(self.sim.run("peux tu mettre la musique du salon en pause")["intent"], "PauseSalon")
        self.verifier_refus("Joue partout dans la maison", "Dites par exemple")

    def test_volume_ecrit_limites_et_refus(self):
        for valeur, volume in (("zéro pour cent", 0), ("6 %", 6), ("11%", 11),
                               ("douze", 12), ("quinze pour cent", 15)):
            resultat = self.sim.run("Regle le volume de la cuisine a " + valeur)
            self.assertTrue(resultat["ok"])
            self.assertEqual(resultat["rooms"]["Cuisine"]["volume"], volume)
        self.verifier_refus("Monte le volume de la cuisine", "plafond")
        for valeur in ("16 %", "-1", "3,5", "cent", "1000"):
            self.verifier_refus("Mets le volume du salon à " + valeur, "15 pour cent")
        self.assertEqual(self.sim.run("Baisse le son dans la cuisine")["rooms"]["Cuisine"]["volume"], 13)

    def test_refus_et_file_a_un_titre(self):
        for texte in ("1989", "https://exemple.invalid", "x" * 121, ""):
            self.verifier_refus("Joue au salon le titre " + texte, "Donnez un nom")
        self.verifier_refus("Pause au salon", "Aucune lecture")
        self.verifier_refus("Reprends au salon", "pas en pause")
        resultat = self.sim.run("Studio maison, mets au salon le titre La Bohème")
        salon = resultat["rooms"]["Salon"]
        self.assertEqual((salon["title"], salon["position"], salon["count"]), ("La Bohème", 1, 1))
        self.verifier_refus("Titre suivant au salon", "Aucune piste suivante")
        self.verifier_refus("Titre précédent au salon", "Aucune piste précédente")
        self.assertEqual(self.sim.run("Arrête la musique au salon")["rooms"], Simulation().run("")["rooms"])

    def test_reprise_locale_et_transfert_explicite_dans_les_deux_sens(self):
        for source, lieu, origine, cible, destination in (
            ("Salon", "au salon", "du salon", "Cuisine", "dans la cuisine"),
            ("Cuisine", "dans la cuisine", "de la cuisine", "Salon", "au salon"),
        ):
            with self.subTest(source=source):
                sim = Simulation()
                repos = sim.run("")["rooms"]
                lecture = sim.run(f"je voudrais écouter {lieu} l'artiste lila orme")
                self.assertEqual(lecture["intent"], "Artiste" + source)
                self.assertEqual(lecture["rooms"][source]["title"], "lila orme · piste fictive 1")
                self.assertEqual(lecture["rooms"][cible], repos[cible])
                en_cours = sim.run(f"titre suivant {lieu}")["rooms"]
                self.assertEqual(en_cours[source]["position"], 2)

                pause = sim.run(f"peux-tu mettre la musique {origine} en pause")
                self.assertEqual(pause["intent"], "Pause" + source)
                self.assertEqual(pause["rooms"][source], dict(en_cours[source], state="paused"))
                reprise = sim.run(f"continue la lecture {lieu}")
                self.assertEqual(reprise["intent"], "Reprendre" + source)
                self.assertEqual(reprise["rooms"], en_cours)

                # Une reprise sur un lecteur vide ne doit jamais déplacer la file de l'autre pièce.
                refus = sim.run(f"continue la lecture {destination}")
                self.assertEqual(refus["intent"], "Reprendre" + cible)
                self.assertFalse(refus["ok"])
                self.assertEqual(refus["rooms"], en_cours)

                transfert = sim.run(f"fais passer la musique {origine} {destination}")
                self.assertEqual(transfert["intent"], "Transferer" + cible)
                self.assertEqual(transfert["rooms"][source], repos[source])
                self.assertEqual(transfert["rooms"][cible],
                                 dict(en_cours[source], volume=repos[cible]["volume"]))

    def test_transport_et_transfert_aller_retour(self):
        for genre in ("l’artiste", "l’album", "la playlist"):
            with self.subTest(genre=genre):
                etat = self.sim.run(f"Joue au salon {genre} Démo")["rooms"]["Salon"]
                self.assertEqual((etat["count"], etat["position"]), (3, 1))
                self.assertEqual(self.sim.run("Pause au salon")["rooms"]["Salon"]["state"], "paused")
                self.verifier_refus("Transfère la musique dans la cuisine", "en cours")
                self.sim.run("Reprends au salon")
                self.sim.run("Titre suivant au salon")
                pieces = self.sim.run("Transfère la musique dans la cuisine")["rooms"]
                self.assertEqual(pieces["Salon"]["state"], "idle")
                self.assertEqual(pieces["Salon"]["count"], 0)
                self.assertEqual(pieces["Cuisine"], {"state": "playing", "volume": 7, "cap": 15,
                    "title": "Démo · piste fictive 2", "position": 2, "count": 3})
                self.sim.run("Piste précédente dans la cuisine")
                retour = self.sim.run("Déplace la musique au salon")["rooms"]
                self.assertEqual(retour["Salon"], etat)
                self.assertEqual(retour["Cuisine"]["count"], 0)

    def test_destination_occupee_et_remplacement_de_file(self):
        self.sim.run("Lance au salon la playlist Démo")
        self.sim.run("Joue dans la cuisine le titre Essai")
        self.verifier_refus("Transfère la musique dans la cuisine", "occupée")
        self.sim.run("Pause dans la cuisine")
        self.verifier_refus("Transfère la musique dans la cuisine", "occupée")
        etat = self.sim.run("Joue au salon le titre Autre")["rooms"]
        self.assertEqual(etat["Salon"]["count"], 1)
        self.assertEqual(etat["Cuisine"]["title"], "Essai")


if __name__ == "__main__":
    unittest.main()
