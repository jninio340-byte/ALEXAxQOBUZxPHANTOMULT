"""Profileur Alexa simulé. Aucun compte réel, aucune commande musicale."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import assistant_alexa as assistant
from connexion_pc import ErreurPC
from lambda_function import Refus
import modele_pieces as voix
from test_assistant_alexa import SKILL
import testeur_vocal as testeur


def foyer(zones):
    modele = voix.generer(zones)["interactionModel"]
    empreinte = assistant._empreinte(assistant._normaliser(modele))
    pieces = {z: dict(nom="Enceinte", cle=f"{i:064x}", plafond=5, lecteur=f"sortie-{i}")
              for i, z in enumerate(zones)}
    return dict(pieces=pieces, serveur="serveur-prive", jeton="jeton-prive", skill=SKILL,
                zones_alexa=zones, modele_alexa=dict(skill=SKILL, serveur="serveur-prive", version="1.3",
                                                    empreinte=empreinte))


class TestCampagne(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Commande réelle interdite")))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.enterContext(patch("assistant_alexa.enregistrer_profil", side_effect=AssertionError("Écriture interdite")))
        self.enterContext(patch("assistant_alexa.ask", side_effect=AssertionError("Commande ASK inattendue")))
        self.enterContext(patch("assistant_alexa.profil_present", return_value=True))
        self.manifeste = self.enterContext(patch("testeur_vocal.manifeste"))
        self.statut = self.enterContext(patch("assistant_alexa._statut_compilation", return_value="SUCCEEDED"))
        self.distant = self.enterContext(patch("assistant_alexa._modele_distant"))
        self.ask = self.enterContext(patch("testeur_vocal.ask"))
        self.ouvrir(["Salon", "Cuisine", "Chambre 2"])

    def ouvrir(self, zones):
        self.profil = foyer(zones)
        modele = voix.generer(zones)["interactionModel"]
        self.distant.return_value = (assistant._normaliser(modele), "etag-prive")
        self.commandes = [i for i in modele["languageModel"]["intents"] if not i["name"].startswith("AMAZON.")]

    def verifier_confidentialite(self, reponse):
        texte = json.dumps(reponse, ensure_ascii=False)
        for interdit in (SKILL, "serveur-prive", "jeton-prive", "etag-prive", "contenu-prive", "sortie-0"):
            self.assertNotIn(interdit, texte)

    def preparer(self):
        reponse = testeur.preparer(self.profil)
        self.verifier_confidentialite(reponse)
        self.assertTrue(reponse["ok"], reponse["message"])
        self.assertEqual(reponse["local"], len(self.commandes))
        self.version = reponse["version"]
        return reponse["total"]

    def _tester(self, index, **corps):
        self.ask.return_value = dict(statusCode=200, body=corps)
        reponse = testeur.tester(self.profil, self.version, index)
        self.verifier_confidentialite(reponse)
        return reponse

    def intention(self, action, zone, valeur):
        # Construire une réponse de profileur valide avec les véritables noms
        # générés, indépendamment du suffixe employé pour les pièces personnalisées.
        essais = dict(zone=zone, recherche=valeur, niveau=valeur)
        for commande in self.commandes:
            if not commande["name"].startswith(action):
                continue
            slots = {s["name"]: {"value": essais.get(s["name"], "")} for s in commande.get("slots", [])}
            intent = dict(name=commande["name"], slots=slots)
            try:
                demande = voix.decoder(intent, self.profil["zones_alexa"])
            except Refus:
                continue
            if demande["action"] == action and demande["zone"] == zone:
                return intent
        self.fail(f"Aucune intention pour {action} et {zone}")

    def test_serie_complete_avec_controles_locaux_et_version_distante(self):
        avant = deepcopy(self.profil)
        total = self.preparer()
        self.assertEqual(total, 23)
        self.ask.assert_not_called()
        phrases = set()
        for i, cas in enumerate(testeur._cas(self.profil["zones_alexa"])):
            choix = self.intention(cas.action, cas.zone, cas.valeur)
            reponse = self._tester(i, selectedIntent=choix)
            self.assertTrue(reponse["conforme"], reponse)
            self.assertEqual(reponse["classe"], "conforme")
            self.assertEqual((reponse["index"], reponse["total"]), (i, total))
            self.ask.assert_called_with(SKILL, "profile-nlu", "--locale", "fr-FR", "--utterance",
                                        reponse["phrase"], "--full-response")
            phrases.add(reponse["phrase"])
        self.assertEqual(self.ask.call_count, total)
        self.assertEqual(len(phrases), total)
        self.assertTrue({"coupe le son au salon", "stop au salon", "mets en pause dans le salon",
                         "baisse le son dans le salon", "plus fort au salon", "moins fort au salon",
                         "joue get lucky au salon", "mets du daft punk au salon",
                         "joue dans la chambre deux le titre get lucky", "salon", "cuisine", "chambre deux"} <= phrases)
        self.assertEqual((self.manifeste.call_count, self.distant.call_count, self.statut.call_count), (2, 2, 2))
        self.assertEqual(avant, self.profil)

    def test_premiere_piece_personnalisee_et_limite_du_modele(self):
        self.ouvrir(["Terrasse"])
        self.assertEqual(self.preparer(), 19)
        self.assertEqual(testeur._cas(["Terrasse"])[0].phrase, "coupe le son sur la terrasse")
        self.ouvrir([f"Chambre {i+1}" for i in range(voix.MAX_PIECES_ALEXA)])
        self.assertEqual(self.preparer(), 17 + 2 * voix.MAX_PIECES_ALEXA)

    def test_piece_seule_verifie_le_nom_prononce_et_la_destination(self):
        self.ouvrir(["Bureau", "Chambre 2"])
        total = self.preparer()
        for nom, classe in (("chambre deux", "conforme"), ("bureau", "confusion"), ("inconnue", "refus")):
            with self.subTest(nom=nom):
                choix = dict(name="ChoisirPiece", slots={"zone": {"value": nom}})
                resultat = self._tester(total - 1, selectedIntent=choix)
                self.assertEqual(resultat["phrase"], "chambre deux")
                self.assertEqual(resultat["classe"], classe)
                self.assertEqual(resultat["attendu"], "Choix de la pièce · Chambre 2")

    def test_confusions_action_piece_parametre_et_refus(self):
        self.preparer()
        for index, action, zone, valeur in ((0, "Monter", "Salon", ""), (1, "Reprendre", "Salon", ""),
                                             (2, "Pause", "Cuisine", ""), (11, "Volume", "Salon", "3"),
                                             (12, "Titre", "Salon", "contenu-prive")):
            with self.subTest(index=index):
                choix = self.intention(action, zone, valeur)
                reponse = self._tester(index, selectedIntent=choix)
                self.assertTrue(reponse["ok"])
                self.assertFalse(reponse["conforme"])
                self.assertEqual(reponse["classe"], "confusion")
                self.assertTrue(reponse["conseil"])
        for corps in (dict(sessionEnded=True), dict(selectedIntent=None),
                      dict(selectedIntent={"name": "AMAZON.FallbackIntent"}),
                      dict(selectedIntent={"name": "AMAZON.StopIntent"}),
                      dict(selectedIntent={"name": "contenu-prive"})):
            self.assertEqual(self._tester(1, **corps)["classe"], "refus")

    def test_pas_de_substitution_avec_les_resolutions_distantes(self):
        self.preparer()
        choix = self.intention("Titre", "Salon", "GET LUCKY")
        choix["slots"]["recherche"]["resolutions"] = {"name": "contenu-prive"}
        choix["slots"]["intrus"] = {"value": "contenu-prive"}
        self.assertTrue(self._tester(12, selectedIntent=choix)["conforme"])
        choix["slots"]["recherche"] = {"resolutions": {"value": "get lucky"}}
        self.assertFalse(self._tester(12, selectedIntent=choix)["conforme"])

    def test_piece_dans_le_champ_de_recherche_comme_dans_le_relais(self):
        self.preparer()
        for i, texte in ((6, "du daft punk au salon"), (7, "get lucky au salon")):
            choix = dict(name="MusiqueIci", slots={"recherche": {"value": texte}})
            self.assertTrue(self._tester(i, selectedIntent=choix)["conforme"])
            choix["slots"]["recherche"]["value"] = texte.replace("au salon", "dans la cuisine")
            r = self._tester(i, selectedIntent=choix)
            self.assertEqual(r["classe"], "confusion")
            self.assertIn("Cuisine", r["observe"])

    def test_un_mauvais_routage_local_bloque_la_serie_avant_toute_requete(self):
        with patch.object(voix, "decoder", return_value={"action": "Monter", "zone": "Cuisine"}):
            self.assertFalse(testeur.preparer(self.profil)["ok"])
        self.manifeste.assert_not_called()
        self.ask.assert_not_called()

    def test_legacy_et_profils_ne_correspondant_plus_a_la_synchronisation(self):
        for champ in ("modele_alexa", "zones_alexa"):
            ancien = self.profil.copy()
            ancien.pop(champ)
            self.assertFalse(testeur.preparer(ancien)["ok"])
        for variante in (dict(self.profil, serveur="autre"), dict(self.profil, skill="autre"),
                         dict(self.profil, pieces={}), dict(self.profil, modele_alexa={})):
            self.assertFalse(testeur.preparer(variante)["ok"])
        self.profil["modele_alexa"]["empreinte"] = "version-ancienne"
        self.assertFalse(testeur.preparer(self.profil)["ok"])
        self.manifeste.assert_not_called()
        self.ask.assert_not_called()

    def test_interruption_n_envoie_pas_les_phrases_suivantes(self):
        total = self.preparer()
        for index in (-1, True, 0.1, total, "contenu-prive"):
            self.assertFalse(self._tester(index)["ok"])
        self.assertFalse(testeur.tester(self.profil, "autre", 0)["ok"])
        self.ask.assert_not_called()
        self.assertTrue(self._tester(0, selectedIntent=None)["ok"])
        self.ask.assert_called_once()
        self.profil["zones_alexa"].reverse()
        self.assertFalse(self._tester(1, selectedIntent=None)["ok"])
        self.ask.assert_called_once()

    def test_refus_techniques_distincts_des_confusions(self):
        total = self.preparer()
        self.ask.side_effect = ErreurPC("contenu-prive")
        r = self._tester(0)
        self.assertFalse(r["ok"])
        self.assertNotIn("conforme", r)
        self.ask.side_effect = None
        self.assertFalse(self._tester(0, erreur="contenu-prive")["ok"])
        self.statut.return_value = "IN_PROGRESS"
        self.assertFalse(testeur.preparer(self.profil)["ok"])
        self.statut.return_value = "SUCCEEDED"
        self.distant.return_value = (None, "")
        self.assertFalse(testeur.preparer(self.profil)["ok"])
        self.assertFalse(self._tester(total-1, selectedIntent=None)["ok"])
        self.manifeste.side_effect = ErreurPC("contenu-prive")
        r = testeur.preparer(self.profil)
        self.assertFalse(r["ok"])
        self.verifier_confidentialite(r)
