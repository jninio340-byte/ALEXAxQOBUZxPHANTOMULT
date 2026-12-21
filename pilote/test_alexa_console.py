"""Vérifier la préparation et la relecture du kit, sans accès à Amazon."""
from contextlib import redirect_stderr, redirect_stdout
import csv
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import alexa_console as kit
from simulation import _reconnaitre


NB_COMMANDES = 26
NB_PHRASES = 182


class TestConsole(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.execution = self.enterContext(patch("subprocess.run"))
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.base)}))
        self.ask = self.enterContext(patch("shutil.which", return_value=str(self.base / "ask.cmd")))

    def test_kit_sans_secret_et_sans_ecrasement(self):
        dossier = kit.preparer()
        self.assertEqual(dossier.parent, self.base / "StudioMaison" / "Alexa")
        self.assertEqual({p.name for p in dossier.iterdir()},
                         {"fr-FR.json", "lambda.zip", "tests.csv", "ALEXA.md"})
        self.assertEqual((dossier / "fr-FR.json").read_bytes(), kit.MODELE.read_bytes())
        with ZipFile(dossier / "lambda.zip") as archive:
            self.assertEqual(archive.namelist(), ["lambda_function.py"])
            self.assertEqual(archive.read("lambda_function.py"),
                             (kit.PILOTE / "lambda_function.py").read_bytes())
        releve = dossier / "tests.csv"
        self.assertEqual(kit.bilan(releve), (0, [], NB_PHRASES))
        releve.write_text("test fictif", encoding="utf-8")
        self.assertNotEqual(kit.preparer(), dossier)
        self.assertEqual(releve.read_text(encoding="utf-8"), "test fictif")

    def test_refus_sortie_dans_git(self):
        (self.base / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "Git"):
            kit.preparer()
        self.assertFalse((self.base / "StudioMaison").exists())

    def test_chaque_phrase_et_son_parametre_en_simulation(self):
        cas = kit.corpus()
        self.assertEqual(len(cas), NB_PHRASES)
        self.assertEqual(len({ligne[0] for ligne in cas}), len(cas))
        self.assertEqual(len(kit.NAMES), NB_COMMANDES)
        self.assertEqual({ligne[1] for ligne in cas[:NB_COMMANDES]}, set(kit.NAMES))
        for phrase, nom, champ, valeur in cas:
            with self.subTest(phrase=phrase):
                attente = {champ: {"name": champ, "value": valeur}} if champ else {}
                self.assertEqual(_reconnaitre(phrase), (nom, attente))

    def ecrire(self, lignes):
        fichier = self.base / "essais.csv"
        with fichier.open("w", newline="", encoding="utf-8-sig") as sortie:
            ecriture = csv.writer(sortie, delimiter=";")
            ecriture.writerow(kit.COLONNES)
            ecriture.writerows(lignes)
        return fichier

    def test_bilan_distingue_ecarts_omissions_et_resultats_complets(self):
        lignes = [[*ligne, *ligne[1:]] for ligne in kit.corpus()]
        lignes[0][-1] = lignes[0][-1].upper()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(kit.main(["--bilan", str(self.ecrire(reversed(lignes)))]), 0)
        lignes[0][-3] = "TitreCuisine"
        lignes[1][-2] = "autre_champ"
        lignes[2][-1] = "autre valeur"
        lignes[3][-3:] = ["", "", ""]
        lignes[4][-3] = "aucune"
        fichier = self.ecrire(lignes)
        self.assertEqual(kit.bilan(fichier), (len(lignes) - 5, [2, 3, 4, 6], 1))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(kit.main(["--bilan", str(fichier)]), 1)

    def test_bilan_refuse_corpus_modifie_ou_tronque(self):
        lignes = [[*ligne, "", "", ""] for ligne in kit.corpus()]
        for invalide in (lignes[:-1], lignes + [lignes[0]], [lignes[1][:-1]], []):
            with self.assertRaises(ValueError):
                kit.bilan(self.ecrire(invalide))
        lignes[0][1] = "IntentionModifiee"
        with self.assertRaises(ValueError):
            kit.bilan(self.ecrire(lignes))

    def test_profiler_exige_outil_et_identifiant_valides(self):
        with self.assertRaisesRegex(ValueError, "Identifiant"):
            kit.profiler("amzn1.ask.skill.test & autre")
        for introuvable in (None, str(kit.PILOTE / "ask.cmd")):
            self.ask.return_value = introuvable
            with self.assertRaisesRegex(ValueError, "introuvable"):
                kit.profiler("amzn1.ask.skill.test")
        self.execution.assert_not_called()
        self.assertFalse((self.base / "StudioMaison").exists())

    def test_outil_prive_sans_changer_le_path(self):
        prive = self.base / "StudioMaison" / "Alexa" / "outils" / "node_modules" / ".bin" / "ask.cmd"
        prive.parent.mkdir(parents=True)
        prive.touch()
        self.assertEqual(kit.trouver_ask(), self.ask.return_value)
        self.ask.return_value = None
        self.assertEqual(kit.trouver_ask(), str(prive))
        self.execution.assert_not_called()

    def test_profiler_developpement_par_commande_ou_par_phrase(self):
        def simuler(arguments, **options):
            self.assertEqual(arguments[:-1], [self.ask.return_value, "smapi", "profile-nlu",
                                              "--skill-id", "amzn1.ask.skill.test", "--stage",
                                              "development", "--locale", "fr-FR", "--utterance"])
            self.assertIs(options["stdin"], subprocess.DEVNULL)
            self.assertIs(options["stderr"], subprocess.DEVNULL)
            self.assertTrue(options["check"])
            self.assertFalse(options.get("shell"))
            nom, champs = _reconnaitre(arguments[-1])
            contenu = {"selectedIntent": {"name": nom, "slots": champs},
                       "consideredIntents": [{"name": "Autre"}], "multiTurn": {"token": "fictif"}}
            return subprocess.CompletedProcess(arguments, 0, stdout=json.dumps(contenu).encode())

        self.execution.side_effect = simuler
        with redirect_stdout(io.StringIO()):
            partiel = kit.profiler("amzn1.ask.skill.test")
            self.assertEqual(self.execution.call_count, NB_COMMANDES)
            self.execution.reset_mock()
            total = kit.profiler("amzn1.ask.skill.test", toutes=True)
            self.assertEqual(self.execution.call_count, NB_PHRASES)
        self.assertNotEqual(partiel, total)
        self.assertEqual(kit.bilan(partiel), (NB_COMMANDES, [], NB_PHRASES - NB_COMMANDES))
        self.assertEqual(kit.bilan(total), (NB_PHRASES, [], 0))
        self.assertNotIn("fictif", total.read_text(encoding="utf-8-sig"))

    def test_profiler_interruption_conserve_les_resultats_sans_journal(self):
        reponse = b'{"selectedIntent":{"name":"TitreCuisine"}}'
        self.execution.side_effect = [subprocess.CompletedProcess([], 0, stdout=reponse),
                                      subprocess.CalledProcessError(1, ["prive"], stderr=b"fictif")]
        sortie = io.StringIO()
        with redirect_stdout(sortie), redirect_stderr(sortie), self.assertRaises(SystemExit) as statut:
            kit.main(["--profiler", "amzn1.ask.skill.test"])
        self.assertEqual(statut.exception.code, 2)
        self.assertEqual(self.execution.call_count, 2)
        self.assertIn("phrase 2", sortie.getvalue())
        self.assertNotIn("fictif", sortie.getvalue())
        chemin, = self.base.rglob("tests.csv")
        self.assertEqual(kit.bilan(chemin), (0, [2], NB_PHRASES - 1))

    def test_reponse_sans_choix_ou_invalide(self):
        self.assertEqual(kit.lire_reponse('{"selectedIntent":null}'), ("aucune", "", ""))
        with self.assertRaises(KeyError):
            kit.lire_reponse('{"consideredIntents":[{"name":"TitreSalon"}]}')
        for valeur in ("=formule", " +1", "@texte", "deux\nlignes"):
            contenu = {"name": "recherche", "value": valeur}
            choix = {"name": "TitreSalon", "slots": {"recherche": contenu}}
            with self.assertRaises(ValueError):
                kit.lire_reponse(json.dumps({"selectedIntent": choix}))


if __name__ == "__main__":
    unittest.main()
