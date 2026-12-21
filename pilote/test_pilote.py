"""Contrats Alexa et REST du pilote. Lancer python -m unittest -v dans ce dossier."""
import http.client
import json
import os
from pathlib import Path
import re
import unittest
from unittest.mock import Mock, patch

import lambda_function as pilote


SKILL = "amzn1.ask.skill.exemple"
JETON = "jeton-fictif-unique"
SALON = "media_player.ma_salon"
CUISINE = "media_player.ma_cuisine"
LECTEURS = {"Salon": SALON, "Cuisine": CUISINE}
MEDIAS = {"Titre": "track", "Artiste": "artist", "Album": "album", "Playlist": "playlist"}
COMMANDES = {"Pause": "media_pause", "Arreter": "media_stop", "Suivant": "media_next_track",
             "Precedent": "media_previous_track", "Reprendre": "media_play"}
ACTIONS = set(MEDIAS) | set(COMMANDES) | {"Volume", "Monter", "Baisser", "Transferer"}


def lire(lecteur, etat="playing", volume=0.1, groupe=None):
    attributs = {"volume_level": volume, "group_members": groupe or [lecteur]}
    return "/api/states/" + lecteur, None, {"state": etat, "attributes": attributs}


def envoyer(service, lecteur, **valeurs):
    return "/api/services/" + service, {"entity_id": lecteur, **valeurs}, []


class Modele(unittest.TestCase):
    def test_modele_et_routage(self):
        fichier = Path(__file__).with_name("fr-FR.json")
        modele = json.loads(fichier.read_text(encoding="utf-8"))["interactionModel"]["languageModel"]
        self.assertEqual(modele["invocationName"], "studio maison")
        noms = {a + z for a in ACTIONS for z in LECTEURS}
        integrees = {"AMAZON." + n + "Intent" for n in ("Stop", "Cancel", "Help", "Fallback", "NavigateHome")}
        intentions = {i["name"]: i for i in modele["intents"]}
        self.assertEqual(len(intentions), len(modele["intents"]))
        self.assertEqual(set(intentions), noms | integrees)
        self.assertEqual(set(pilote.NAMES), noms)
        phrases = set()
        for zone, lieu, de in (("Salon", "au salon", "du salon"),
                               ("Cuisine", "dans la cuisine", "de la cuisine")):
            exemples = {"Titre": f"jouer {lieu} le titre {{recherche}}",
                        "Artiste": f"jouer {lieu} l'artiste {{recherche}}",
                        "Volume": f"régler le volume {de} à {{niveau}} pour cent",
                        "Suivant": f"passer au titre suivant {lieu}",
                        "Transferer": f"transférer la musique {lieu}"}
            for action in ACTIONS:
                intention = intentions[action + zone]
                slots = []
                if action in MEDIAS:
                    slots = [{"name": "recherche", "type": "AMAZON.SearchQuery"}]
                elif action == "Volume":
                    slots = [{"name": "niveau", "type": "AMAZON.NUMBER"}]
                self.assertEqual(intention.get("slots", []), slots)
                self.assertTrue(intention["samples"])
                if action in exemples:
                    self.assertIn(exemples[action], intention["samples"])
                for phrase in intention["samples"]:
                    self.assertNotIn(phrase, phrases)
                    phrases.add(phrase)
                    self.assertIn(zone.lower(), phrase)
                    self.assertEqual(re.findall(r"{([^}]+)}", phrase), [s["name"] for s in slots])
                    if action in MEDIAS:
                        self.assertTrue(phrase.endswith(" {recherche}"), phrase)


class Pilote(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"SKILL_ID": SKILL, "HA_URL": "https://foyer.invalid:443/",
                         "LECTEUR_SALON": SALON, "LECTEUR_CUISINE": CUISINE,
                         "PLAFOND_CUISINE": "12"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        # Interdire toute connexion, même en cas de régression vers HTTP simple.
        reseau = patch("socket.socket.connect", side_effect=AssertionError("Accès réseau inattendu"))
        reseau.start()
        self.addCleanup(reseau.stop)

    def invoquer(self, nom, *etapes, skill=SKILL, jeton=JETON, statut=200, erreur=None,
                 type_requete="IntentRequest", **slots):
        """Chaque étape attendue contient le chemin, le corps envoyé et le JSON reçu."""
        systeme = {"application": {"applicationId": skill},
                   "user": {} if jeton is None else {"accessToken": jeton}}
        intention = {"name": nom, "slots": {k: {"name": k, "value": v} for k, v in slots.items()}}
        evenement = {"context": {"System": systeme},
                     "request": {"type": type_requete, "intent": intention}}
        connexions = [Mock() for _ in etapes]
        for connexion, (_, _, contenu) in zip(connexions, etapes):
            reponse = connexion.getresponse.return_value
            reponse.status = 200
            reponse.read.return_value = json.dumps(contenu).encode()
        if connexions:
            derniere = connexions[-1].getresponse
            derniere.return_value.status = statut
            derniere.return_value.getheader.return_value = "https://autre.invalid/"
            derniere.side_effect = erreur
        with patch("http.client.HTTPSConnection", side_effect=connexions) as https:
            resultat = pilote.lambda_handler(evenement, None)
        self.assertEqual(https.call_count, len(etapes))
        for appel, connexion, (chemin, corps, _) in zip(https.call_args_list, connexions, etapes):
            self.assertEqual(appel.args, ("foyer.invalid",))
            self.assertGreater(appel.kwargs["timeout"], 0)
            connexion.request.assert_called_once()
            methode, url, contenu, entetes = connexion.request.call_args.args
            self.assertEqual((methode, url), ("GET" if corps is None else "POST", chemin))
            self.assertEqual(None if contenu is None else json.loads(contenu), corps)
            self.assertEqual(entetes["Authorization"], "Bearer " + JETON)
            self.assertEqual(entetes["Content-Type"], "application/json")
            connexion.close.assert_called_once()
        self.assertNotIn(JETON, json.dumps(resultat))
        self.assertEqual(resultat["version"], "1.0")
        return resultat["response"]

    def verifier(self, extrait, *args, **kwargs):
        reponse = self.invoquer(*args, **kwargs)
        self.assertIn(extrait, reponse["outputSpeech"]["text"])
        self.assertTrue(reponse["shouldEndSession"])
        return reponse

    def test_recherches_sur_les_deux_lecteurs(self):
        for zone, lecteur in LECTEURS.items():
            for action, genre in MEDIAS.items():
                with self.subTest(nom=action + zone):
                    lecture = envoyer("music_assistant/play_media", lecteur, media_type=genre,
                                      media_id="La Bohème", enqueue="replace")
                    self.verifier("Lecture demandée", action + zone, lire(lecteur), lecture,
                                  recherche=" La Bohème ")

    def test_commandes_sur_les_deux_lecteurs(self):
        for zone, lecteur in LECTEURS.items():
            for action, service in COMMANDES.items():
                with self.subTest(nom=action + zone):
                    etat = "paused" if action == "Reprendre" else "playing"
                    self.verifier("Commande envoyée", action + zone, lire(lecteur, etat),
                                  envoyer("media_player/" + service, lecteur))

    def test_volume_et_limites(self):
        for zone, lecteur in LECTEURS.items():
            plafond = 15 if zone == "Salon" else 12
            for action, avant, apres, slots in (
                ("Volume", 10, 0, {"niveau": "0"}),
                ("Volume", 10, plafond, {"niveau": str(plafond)}),
                ("Monter", 5, 7, {}), ("Monter", plafond - 1, plafond, {}),
                ("Baisser", 10, 8, {}), ("Baisser", 1, 0, {}), ("Baisser", 40, plafond, {}),
            ):
                with self.subTest(zone=zone, action=action, avant=avant, apres=apres):
                    self.verifier(f"{apres} pour cent", action + zone, lire(lecteur, volume=avant / 100),
                                  envoyer("media_player/volume_set", lecteur, volume_level=apres / 100),
                                  **slots)
            self.verifier("plafond", "Monter" + zone, lire(lecteur, volume=plafond / 100))
            for niveau in ("", "-1", "3.5", "cent", str(plafond + 1), "1000"):
                self.verifier("Choisissez", "Volume" + zone, niveau=niveau)

    def test_volume_inconnu_ou_trop_fort(self):
        for niveau in (None, True, "0.1", -0.2, 1.1):
            self.verifier("Volume inconnu", "MonterSalon", lire(SALON, volume=niveau))
        for nom in ("SuivantSalon", "TransfererSalon", "ReprendreSalon"):
            self.verifier("Baissez", nom, lire(SALON, volume=0.16))
        self.verifier("Baissez", "TitreCuisine", lire(CUISINE, volume=0.13), recherche="Jazz")
        for nom in ("Pause", "Arreter"):
            self.verifier("Commande envoyée", nom + "Salon", lire(SALON, volume=None),
                          envoyer("media_player/" + COMMANDES[nom], SALON))

    def test_transferts_dans_les_deux_sens(self):
        for zone, cible in LECTEURS.items():
            source = SALON if cible == CUISINE else CUISINE
            self.verifier("Transfert demandé", "Transferer" + zone, lire(cible, "idle"), lire(source),
                          envoyer("music_assistant/transfer_queue", cible, source_player=source,
                                  auto_play=True))

    def test_refus_transfert_et_reprise(self):
        for etat in ("playing", "paused"):
            self.verifier("occupée", "TransfererSalon", lire(SALON, etat))
        self.verifier("en cours", "TransfererCuisine", lire(CUISINE, "idle"), lire(SALON, "paused"))
        self.verifier("Séparez", "TransfererCuisine", lire(CUISINE, "idle"),
                      lire(SALON, groupe=[SALON, CUISINE]))
        self.verifier("pas en pause", "ReprendreCuisine", lire(CUISINE))

    def test_etats_inutilisables(self):
        for etat in ("unknown", "unavailable", None):
            self.verifier("indisponible", "SuivantSalon", lire(SALON, etat))
        self.verifier("Séparez", "PauseSalon", lire(SALON, groupe=[SALON, CUISINE]))
        self.verifier("réglages", "PauseSalon", ("/api/states/" + SALON, None, []))

    def test_recherches_refusees(self):
        for texte in ("", " ", "12345", "https://exemple.invalid", "a/b", ".fichier", "a\nb", "x"*121):
            self.verifier("Donnez", "AlbumSalon", recherche=texte)

    def test_isolation_skill_et_liaison_de_compte(self):
        self.verifier("pas autorisée", "PauseSalon", skill="autre")
        for jeton in (None, ""):
            reponse = self.verifier("Associez", "PauseSalon", jeton=jeton)
            self.assertEqual(reponse["card"]["type"], "LinkAccount")
        for code in (401, 403):
            reponse = self.verifier("Associez", "PauseSalon", lire(SALON), statut=code)
            self.assertEqual(reponse["card"]["type"], "LinkAccount")
        del os.environ["SKILL_ID"]
        self.verifier("pas autorisée", "PauseSalon")

    def test_configuration_et_https_obligatoire(self):
        for url in ("http://foyer.invalid", "https://foyer.invalid:8123",
                    "https://foyer.invalid/api", "https://user@foyer.invalid",
                    "https://foyer.invalid/?test=1", "https://foyer.invalid/#page"):
            with patch.dict(os.environ, HA_URL=url):
                self.verifier("sécurisée", "PauseSalon")
        for lecteur in (SALON, "switch.salon", "media_player.ma_cuisine/"):
            with patch.dict(os.environ, LECTEUR_CUISINE=lecteur):
                self.verifier("deux lecteurs", "PauseSalon")
        for plafond in ("0", "101"):
            with patch.dict(os.environ, PLAFOND_SALON=plafond):
                self.verifier("plafond", "PauseSalon")

    def test_refus_http_sans_redirection_ni_repetition(self):
        for code in (301, 302, 303, 307, 308, 400, 404, 429, 500, 503):
            with self.subTest(code=code):
                self.verifier("refusé", "SuivantSalon", lire(SALON), statut=code)
                self.verifier("refusé", "SuivantSalon", lire(SALON),
                              envoyer("media_player/media_next_track", SALON), statut=code)

    def test_interruption_sans_repetition(self):
        for erreur in (TimeoutError(), http.client.HTTPException()):
            self.verifier("Pas de confirmation", "SuivantSalon", lire(SALON),
                          envoyer("media_player/media_next_track", SALON), erreur=erreur)

    def test_dialogue_sans_contact_avec_le_foyer(self):
        for nom in ("AMAZON.HelpIntent", "AMAZON.FallbackIntent", "PauseBureau"):
            self.assertFalse(self.invoquer(nom)["shouldEndSession"])
        for nom in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            self.verifier("À bientôt", nom)
        self.assertIn("reprompt", self.invoquer("", type_requete="LaunchRequest"))
        self.assertEqual(self.invoquer("", type_requete="SessionEndedRequest"), {})


if __name__ == "__main__":
    unittest.main()
