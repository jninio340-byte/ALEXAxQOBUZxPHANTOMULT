"""Exemples fr-FR de Studio Maison 1.3, sans API Amazon ni lecteur réel."""
import json
import re
import unittest

from lambda_function import NAMES, Refus
from lexique_pc import COMMANDES, RECHERCHES
from modele_pieces import (MODELE, MAX_PIECES_ALEXA, decoder, exemples_commandes,
                           generer, _lieux, _oral)


ZONES = ["Salon", "Cuisine", "Chambre 2", "Bureau", "Entrée", "Terrasse"]


def intention(nom, **champs):
    return {"name": nom, "slots": {c: {"name": c, "value": v} for c, v in champs.items()}}


def phrases(zones):
    """Instancier les exemples tels qu’ils figurent dans le modèle, sans deviner le NLU."""
    for i in generer(zones)["interactionModel"]["languageModel"]["intents"]:
        for texte in i.get("samples", []):
            for zone in (zones if "{zone}" in texte else [None]):
                valeurs = dict(zone=_oral(zone) if zone else "", destination="cuisine", niveau="5",
                               minutes="10", recherche="nuages")
                if zone == "Cuisine" and "{destination}" in texte:
                    continue
                champs = {s["name"]: valeurs[s["name"]] for s in i.get("slots", [])}
                yield texte.format(**valeurs), intention(i["name"], **champs)


class Lexique(unittest.TestCase):
    def test_commandes_historiques_et_lieux_supplementaires(self):
        compilation = dict(phrases(["Salon", "Cuisine"]))
        for i in json.loads(MODELE.read_bytes())["interactionModel"]["languageModel"]["intents"]:
            if i["name"] not in NAMES or i["name"].startswith("Transferer"):
                continue
            for texte in i["samples"]:
                demande = compilation[texte.format(niveau="5", recherche="nuages")]
                r = decoder(demande, ZONES)
                self.assertEqual((r["action"], r["zone"]), NAMES[i["name"]])
        for texte, action, zone in (
            ("coupe le son au salon", "Muet", "Salon"),
            ("remets le son au salon", "Son", "Salon"),
            ("stop au salon", "Arreter", "Salon"),
            ("mets en pause dans le salon", "Pause", "Salon"),
            ("baisse le son dans le salon", "Baisser", "Salon"),
            ("plus fort au salon", "Monter", "Salon"),
            ("moins fort au salon", "Baisser", "Salon"),
            ("relance la musique au salon", "Reprendre", "Salon"),
            ("allume la musique au salon", "Reprendre", "Salon"),
            ("joue dans le salon le titre nuages", "Titre", "Salon"),
            ("joue dans la pièce salon le titre nuages", "Titre", "Salon"),
            ("joue dans la pièce cuisine le titre nuages", "Titre", "Cuisine"),
            ("arrête la musique dans 10 minutes au salon", "Minuterie", "Salon"),
            ("annule la minuterie au salon", "AnnulerMinuterie", "Salon"),
            ("répète ce titre au salon", "RepeterTitre", "Salon"),
            ("qui chante cette chanson au salon", "Info", "Salon"),
            ("active la lecture aléatoire au salon", "Aleatoire", "Salon"),
            ("ajoute ce titre à mes favoris", "Favori", None),
            ("titre suivant", "Suivant", None),
            ("arrête la musique partout", "Arreter", "*"),
            ("joue dans toutes les pièces le titre nuages", "Titre", "*"),
        ):
            with self.subTest(texte=texte):
                r = decoder(compilation[texte], ZONES)
                self.assertEqual((r["action"], r["zone"]), (action, zone))
        self.assertNotIn("stop", compilation)

    def test_recherche_avant_piece_et_type_de_recherche(self):
        for nom, texte, action, valeur, zone in (
            ("ArtisteIci", "daft punk au salon", "Artiste", "daft punk", "Salon"),
            ("MusiqueIci", "du daft punk au salon", "Artiste", "daft punk", "Salon"),
            ("MusiqueIci", "de la musique de daft punk au salon", "Artiste", "daft punk", "Salon"),
            ("MusiqueIci", "get lucky au salon", "Musique", "get lucky", "Salon"),
            ("MusiqueIci", "daft punk dans le salon", "Musique", "daft punk", "Salon"),
            ("MusiqueIci", "dans le salon le titre get lucky", "Titre", "get lucky", "Salon"),
            ("MusiqueIci", "l’album random access memories au salon", "Album", "random access memories", "Salon"),
            ("MusiqueIci", "ma playlist du matin au salon", "Playlist", "du matin", "Salon"),
            ("PlaylistIci", "jazz dans la cuisine", "Playlist", "jazz", "Cuisine"),
            ("TitreIci", "get lucky dans la chambre deux", "Titre", "get lucky", "Chambre 2"),
            ("TitreIci", "get lucky dans la chambre 2", "Titre", "get lucky", "Chambre 2"),
            ("TitreIci", "get lucky dans l' entrée", "Titre", "get lucky", "Entrée"),
            ("TitreIci", "get lucky dans l'entree", "Titre", "get lucky", "Entrée"),
            ("TitreSalon", "Au soleil", "Titre", "Au soleil", "Salon"),
            ("TitreSalon", "Dans la maison vide", "Titre", "Dans la maison vide", "Salon"),
            ("TitreSalon", "Au salon des artistes", "Titre", "Au salon des artistes", "Salon"),
            ("TitreIci", "get lucky", "Titre", "get lucky", None),
            ("TitrePartout", "les nuages", "Titre", "les nuages", "*"),
            ("AjouterSalon", "get lucky à la file d’attente", "Ajouter", "get lucky", "Salon"),
            ("AjouterSalon", "get lucky à la file d' attente", "Ajouter", "get lucky", "Salon"),
        ):
            with self.subTest(nom=nom, texte=texte):
                r = decoder(intention(nom, recherche=texte), ZONES)
                self.assertEqual(r, dict(action=action, valeur=valeur, zone=zone, destination=None))

    def test_transfert_et_noms_prononces(self):
        compilation = dict(phrases(ZONES))
        r = decoder(compilation["transfère la musique du salon vers la cuisine"], ZONES)
        self.assertEqual(r, dict(action="Transferer", zone="Salon", destination="Cuisine", valeur=""))
        r = decoder(compilation["transfère la musique dans la cuisine"], ZONES)
        self.assertEqual(r, dict(action="Transferer", zone=None, destination="Cuisine", valeur=""))
        for chambre in ("chambre deux", "CHAMBRE 2"):
            self.assertEqual(decoder(intention("InfoPiece", zone=chambre), ZONES)["zone"], "Chambre 2")
        self.assertEqual(decoder(intention("InfoPiece", zone="entree"), ZONES)["zone"], "Entrée")

    def test_aucun_repli_sur_piece_memorisee_en_cas_ambigu(self):
        for i in (
            {}, None, {"name": 23}, {"name": "TitreSalon", "slots": []},
            intention("TransfererSalon"), intention("TransfererPiece", zone="Salon", destination="salon"),
            intention("TransfererPiece", destination="Bureau"), intention("MinuteriePiece", zone="Salon"),
            intention("VolumePiece", zone="Cuisine", niveau="?"), intention("VolumePiece", zone="Bureau", niveau="-1"),
            intention("MuetPiece"), intention("MuetPiece", zone="Volcan"), intention("MuetIci", zone="Bureau"),
            intention("PauseIci", destination="Salon"), intention("SuivantPartout"),
            intention("TitreSalon", recherche="gett dans la cuisine"),
            intention("MusiqueIci", recherche="au salon et dans la cuisine le titre get lucky"),
            intention("MusiqueIci", recherche="du rock dans la cave"), intention("MusiqueIci", recherche="en pause"),
            intention("MusiqueIci", recherche="le volume du salon à dix"),
            intention("MusiqueIci", recherche="get lucky dans l'atelier"),
            intention("TitreIci", recherche="get lucky sur l' étage"),
            intention("TitreSalon", recherche="get lucky dans l’atelier"),
            intention("TitreSalon", recherche="get lucky dans l' atelier"),
        ):
            with self.subTest(intention=i), self.assertRaises(Refus):
                decoder(i, ZONES)

    def test_partout_en_mono_et_transfert_refuse_sans_reprise(self):
        mono = ["Salon"]
        modele = dict(phrases(mono))
        for i in (modele["joue dans toutes les pièces le titre nuages"],
                  intention("MusiqueIci", recherche="dans toutes les pièces le titre nuages"),
                  intention("TitrePartout", recherche="nuages")):
            self.assertEqual(decoder(i, mono), dict(action="Titre", zone="Salon", valeur="nuages", destination=None))
        transfert = modele["transfère la musique du salon dans la cuisine"]
        self.assertEqual(transfert["name"], "TransfererPiece")
        with self.assertRaises(Refus):
            decoder(transfert, mono)
        with self.assertRaises(Refus):
            decoder(intention("MusiqueIci", recherche="get lucky dans l’entrée"), mono)

    def test_structure_a_vingt_pieces_et_champs_requis(self):
        zones = [f"Chambre {i + 1}" for i in range(MAX_PIECES_ALEXA)]
        langue = generer(zones)["interactionModel"]["languageModel"]
        self.assertEqual(len(langue["types"][0]["values"]), MAX_PIECES_ALEXA)
        self.assertEqual(len(langue["intents"]), len({i["name"].lower() for i in langue["intents"]}))
        self.assertLessEqual(len(langue["intents"]), 250)
        for i in langue["intents"]:
            if i["name"].startswith("AMAZON."):
                continue
            champs = {slot["name"] for slot in i.get("slots", [])}
            for texte in i["samples"]:
                self.assertEqual(champs, set(re.findall(r"\{([a-z]+)\}", texte)), texte)
                if "recherche" in champs:
                    self.assertTrue(texte.endswith(" {recherche}"))
                    self.assertEqual(texte.count("{recherche}"), 1)
                    self.assertEqual(champs, {"recherche"})
        actions = {decoder(i, ["Salon", "Cuisine"])["action"] for _, i in phrases(["Salon", "Cuisine"])}
        self.assertEqual(actions, set(RECHERCHES) | set(COMMANDES) | {"Transferer", "Choisir"})

    def test_guide_affiche_des_phrases_du_modele(self):
        self.assertEqual(exemples_commandes([]), [])
        for zone in ZONES:
            zones = [zone, "Cuisine"] if zone != "Cuisine" else [zone]
            compilation = dict(phrases(zones))
            for ligne in exemples_commandes(zones):
                phrase = ligne["phrase"].replace("get lucky", "nuages").replace("daft punk", "nuages")
                phrase = phrase.replace("dix minutes", "10 minutes")
                with self.subTest(phrase=phrase):
                    self.assertIn(phrase, compilation)
