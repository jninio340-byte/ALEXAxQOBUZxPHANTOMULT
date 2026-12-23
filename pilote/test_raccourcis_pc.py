"""Alias et réponses ASK simulés, sans requête réelle ni données de foyer."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import assistant_alexa as assistant
from lambda_function import Refus
from modele_pieces import generer
from raccourcis_pc import (actions_raccourcis, decoder_raccourci, decrire_raccourcis,
                           nom_intention, valider_raccourcis)
from test_assistant_alexa import ETAG, MODELE, SERVICE, SKILL, modele, statut
from test_testeur_vocal import foyer
import testeur_vocal as testeur


def alias(phrase="ambiance jazz", action="Playlist", zone="Salon", valeur="matin de test"):
    return dict(phrase=phrase, action=action, zone=zone, valeur=valeur)


class Raccourcis(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Commande réelle")))
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(assistant, "dossier_pc", return_value=self.racine))
        self.enterContext(patch.object(assistant, "profil_present", return_value=True))
        self.sauver = self.enterContext(patch.object(assistant, "enregistrer_profil"))
        doc = {"apis": {"custom": {"endpoint": SERVICE}},
               "publishingInformation": {"locales": {"fr-FR": {"name": "Studio Maison"}}}}
        self.enterContext(patch.object(assistant, "manifeste", return_value=(doc, ETAG)))
        self.enterContext(patch.object(testeur, "manifeste", return_value=(doc, ETAG)))
        self.amazon = MODELE
        self.compilation = "SUCCEEDED"
        self.ask = self.enterContext(patch.object(assistant, "ask", side_effect=self.api))
        self.analyse = self.enterContext(patch.object(testeur, "ask"))
        self.profil = foyer(["Salon", "Cuisine"])
        self.profil["qobuz"] = "qobuz--fictif"

    def api(self, skill, action, *options):
        self.assertEqual(skill, SKILL)
        if action == "get-interaction-model":
            return modele(self.amazon, ETAG)
        if action == "set-interaction-model":
            self.assertEqual(options[options.index("--if-match")+1], ETAG)
            fichier = Path(options[options.index("--interaction-model")+1].removeprefix("file:"))
            self.assertEqual(fichier.parent, self.racine)
            self.amazon = json.loads(fichier.read_bytes())["interactionModel"]
            return {"statusCode": 202}
        if action == "get-skill-status":
            return statut(self.compilation)
        if action in ("set-skill-enablement", "get-skill-enablement-status"):
            return {"statusCode": 204}
        self.fail(f"Opération inattendue {action}")

    def enregistrer(self, *raccourcis):
        self.profil["raccourcis"] = valider_raccourcis(self.profil, list(raccourcis))

    def synchroniser(self, zones=None):
        resultat = assistant.synchroniser(self.profil, zones or ["Salon"])
        self.assertTrue(resultat["ok"], resultat)
        self.assertEqual(list(self.racine.iterdir()), [])
        return self.profil["raccourcis_alexa"]

    def test_sans_raccourci_meme_modele_et_meme_profil_vocal(self):
        zones = ["Salon", "Cuisine"]
        modele_avant = generer(zones)
        self.assertEqual(modele_avant, generer(zones, []))
        self.assertEqual(decrire_raccourcis(self.profil), [])
        preuve = deepcopy(self.profil["modele_alexa"])
        self.assertEqual(self.synchroniser(zones), [])
        self.assertEqual(self.profil["modele_alexa"], preuve)
        self.assertEqual(testeur.preparer(self.profil)["total"], 21)

    def test_stocker_uniquement_des_commandes_verifiables(self):
        valide = alias("  L’ambiance   Jazz  ", valeur="  concert de test  ")
        self.enregistrer(dict(valide, lecteur="sortie-imposee", plafond=100))
        self.assertEqual(self.profil["raccourcis"], [alias("l'ambiance jazz", valeur="concert de test")])
        self.assertEqual(decrire_raccourcis(self.profil)[0]["routine"], "dis à studio maison l'ambiance jazz")
        for action in actions_raccourcis():
            valeur = {"recherche": "titre fictif", "minutes": "180", "niveau": "5", "": ""}[action["champ"]]
            self.enregistrer(alias("exemple musical", action["action"], valeur=valeur))
        for operation, valeur in (("Volume", "6"), ("Volume", "-1"), ("Volume", True), ("Volume", "5.0"),
                                   ("Minuterie", "0"), ("Minuterie", "181"), ("Pause", "inattendu"),
                                   ("Transferer", "Cuisine"), ("Favori", ""), ("Titre", "https://exemple.org"),
                                   ("Album", "../fichier"), ("Playlist", "09"), ("Artiste", "   ")):
            with self.subTest(operation=operation, valeur=valeur), self.assertRaises(Refus):
                self.enregistrer(alias("exemple musical", operation, valeur=valeur))
        for zone in ("", "Maison", "*", None, ["Salon", "Cuisine"]):
            with self.subTest(zone=zone), self.assertRaises(Refus):
                self.enregistrer(alias(zone=zone))
        self.ask.assert_not_called()

    def test_ambiguite_de_phrase_refusee_avant_envoi(self):
        for phrase in ("", "stop", "quitte", "  ", "bonjour Alexa", "dis à Studio Maison", "annule", "aide",
                       "pause", "écho musique", "mets ma playlist", "mets du jazz", "joue get lucky au salon",
                       "règle le volume du salon à cinq", "stop au salon", "coupe le son dans le salon",
                       "coupe le son dans la cuisine", "monte le volume de la cuisine",
                       "quel est le titre en cours", "voici {zone}", "abc 2", "a"*61, "soir\née"):
            with self.subTest(phrase=phrase), self.assertRaises(Refus):
                self.enregistrer(alias(phrase))
        with self.assertRaises(Refus):
            self.enregistrer(alias("Air d’été"), alias("air d ete", zone="Cuisine"))
        self.ask.assert_not_called()

    def test_choix_de_piece_reserve_seulement_les_formulations_du_foyer(self):
        zones = ["Salon", "Bureau", "Séjour", "Chambre 2"]
        for phrase in ("bureau", "au bureau", "dans le bureau", "pour bureau", "sejour", "chambre deux"):
            with self.subTest(phrase=phrase), self.assertRaisesRegex(Refus, "correspond déjà"):
                generer(zones, [alias(phrase)])
        with self.assertRaises(Refus):
            self.enregistrer(alias("salon"))
        libres = [alias("ambiance bureau"), alias("pour le réveil"), alias("jazz")]
        intentions = generer(zones, libres)["interactionModel"]["languageModel"]["intents"]
        self.assertEqual({i["name"] for i in intentions if i["name"].startswith("Raccourci")},
                         {nom_intention(r) for r in libres})
        self.ask.assert_not_called()

    def test_publication_limitee_et_identite_opaque_stable(self):
        a = alias()
        b = alias("silence en cuisine", "Muet", "Cuisine", "")
        self.enregistrer(a, b)
        self.assertEqual(self.synchroniser(), [a])
        self.assertEqual(self.profil["modele_alexa"]["version"], "1.4")
        contenu = json.dumps(self.amazon, ensure_ascii=False)
        self.assertIn(a["phrase"], contenu)
        for prive in (b["phrase"], a["valeur"], SKILL, self.profil["qobuz"], "sortie-0"):
            self.assertNotIn(prive, contenu)
        intention = nom_intention(a)
        self.assertRegex(intention, r"^Raccourci[a-z]+$")
        self.assertEqual([r["actif"] for r in decrire_raccourcis(self.profil)], [True, False])
        self.assertEqual(decoder_raccourci({"name": intention, "slots": {}}, self.profil),
                         dict(action="Playlist", zone="Salon", valeur=a["valeur"], destination=None))
        for faux in ({"name": intention, "slots": {"zone": {"value": "Cuisine"}}},
                     {"name": nom_intention(b)}, {"name": "PauseSalon"}, None):
            with self.subTest(faux=faux), self.assertRaises(Refus):
                decoder_raccourci(faux, self.profil)
        self.synchroniser(["Cuisine", "Salon"])
        self.assertEqual(decoder_raccourci({"name": intention}, self.profil)["zone"], "Salon")
        for cle in ("serveur", "skill"):
            autre = dict(self.profil, **{cle: "autre"})
            with self.assertRaises(Refus):
                decoder_raccourci({"name": intention}, autre)

    def test_supprimer_modifier_ou_baisser_le_plafond_revoque_sans_delai(self):
        a = alias("ambiance douce", "Volume", valeur="4")
        self.enregistrer(a)
        self.synchroniser()
        ancien = {"name": nom_intention(a)}
        self.assertEqual(decoder_raccourci(ancien, self.profil)["valeur"], "4")
        self.profil["pieces"]["Salon"]["plafond"] = 3
        self.assertFalse(decrire_raccourcis(self.profil)[0]["actif"])
        with self.assertRaises(Refus):
            decoder_raccourci(ancien, self.profil)
        self.enregistrer(dict(a, valeur="2"))
        self.assertNotEqual(nom_intention(a), nom_intention(self.profil["raccourcis"][0]))
        self.compilation = "FAILED"
        self.assertFalse(assistant.synchroniser(self.profil, ["Salon"])["ok"])
        for r in (ancien, {"name": nom_intention(self.profil["raccourcis"][0])}):
            with self.assertRaises(Refus):
                decoder_raccourci(r, self.profil)
        self.compilation = "SUCCEEDED"
        self.synchroniser()
        recu = {"name": nom_intention(self.profil["raccourcis"][0])}
        self.assertEqual(decoder_raccourci(recu, self.profil)["valeur"], "2")
        self.enregistrer()
        with self.assertRaises(Refus):
            decoder_raccourci(recu, self.profil)
        self.assertEqual(self.synchroniser(), [])
        self.assertEqual(self.profil["modele_alexa"]["version"], "1.3")

    def test_commande_du_relais_limitee_a_la_piece_et_au_parametre_du_raccourci(self):
        import alexa_pc
        ligne = alias()
        self.enregistrer(ligne)
        self.synchroniser(["Salon", "Cuisine"])
        self.profil.update(adresse="192.168.10.8", compte="a"*64)
        demande = dict(skill=SKILL, compte=self.profil["compte"], type="IntentRequest",
                       intent={"name": nom_intention(ligne)}, zone="Cuisine", valeur="intrus")
        with patch.object(alexa_pc, "charger_profil", return_value=self.profil), \
                patch.object(alexa_pc, "MusicAssistant") as service, \
                patch("commandes_pc.executer_voix", return_value="OK") as commande:
            alexa_pc.traiter(demande)
            service.return_value.verifier_serveur.assert_called_once_with(self.profil["serveur"])
            commande.assert_called_once_with(service.return_value, self.profil, dict(
                action="Playlist", zone="Salon", valeur=ligne["valeur"], destination=None))
            commande.reset_mock()
            alexa_pc.traiter(dict(demande, compte="b"*64))
            self.enregistrer()
            alexa_pc.traiter(demande)
            commande.assert_not_called()

    def test_autotest_verifie_chaque_nom_et_refuse_un_routage_different(self):
        a, b = alias(), alias("silence rapide", "Muet", valeur="")
        self.enregistrer(a, b)
        self.synchroniser()
        plan = testeur.preparer(self.profil)
        self.assertEqual(plan["total"], 21, plan)
        for index, raccourci in enumerate(sorted([a, b], key=nom_intention), start=18):
            nom = nom_intention(raccourci)
            for observe, classe in (("AMAZON.FallbackIntent", "refus"), ("PauseSalon", "confusion"),
                                    (nom, "conforme")):
                self.analyse.return_value = dict(statusCode=200, body={"selectedIntent": {"name": observe}})
                resultat = testeur.tester(self.profil, plan["version"], index)
                self.assertEqual(resultat["classe"], classe, resultat)
                self.assertEqual(resultat["phrase"], raccourci["phrase"])
                self.analyse.assert_called_with(SKILL, "profile-nlu", "--locale", "fr-FR", "--utterance",
                                                 raccourci["phrase"], "--full-response")
        self.analyse.return_value = dict(statusCode=200, body={"selectedIntent": {
            "name": "ChoisirPiece", "slots": {"zone": {"value": "salon"}}}})
        fin = testeur.tester(self.profil, plan["version"], 20)
        self.assertTrue(fin["conforme"], fin)
        self.assertEqual(fin["phrase"], "salon")
        self.enregistrer()
        self.assertFalse(testeur.tester(self.profil, plan["version"], 18)["ok"])
        self.assertFalse(testeur.preparer(self.profil)["ok"])

    def test_capacite_avec_vingt_pieces_et_cinquante_raccourcis(self):
        zones = [f"Chambre {i+1}" for i in range(20)]
        profil = foyer(zones)
        tous = [alias(f"ambiance {a}a{b}", "Info", zones[i % len(zones)], "")
                for i, (a, b) in enumerate((a, b) for a in "abcde" for b in "abcdefghij")]
        liste = valider_raccourcis(profil, tous)
        commandes = generer(zones, liste)["interactionModel"]["languageModel"]["intents"]
        self.assertLessEqual(len(commandes), 250)
        self.assertEqual(sum(i["name"].startswith("Raccourci") for i in commandes), 50)
        with self.assertRaises(Refus):
            valider_raccourcis(profil, tous + [alias("ambiance suivante", "Info", zones[0], "")])
