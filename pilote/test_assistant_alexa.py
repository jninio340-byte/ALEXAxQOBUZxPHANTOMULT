"""Assistant de création Alexa, exclusivement avec des données et commandes simulées."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch

import assistant_alexa as app


SKILL = "amzn1.ask.skill.11111111-2222-3333-4444-555555555555"
AUTRE = "amzn1.ask.skill.11111111-2222-3333-4444-666666666666"
ETAG = '"revision-fictive"'
SERVICE = {"uri": "arn:aws:lambda:us-east-1:000000000000:function:ReflectorTemplateSkill"}
VIDE = {"languageModel": {"invocationName": "change me",
                         "intents": [{"name": "HelloWorldIntent", "samples": ["bonjour"]},
                                     {"name": "AMAZON.StopIntent"}]}}
MODELE = json.loads(app.MODELE.read_bytes())["interactionModel"]


def ligne(skill=SKILL, nom="Studio Maison", stage="development"):
    return {"skillId": skill, "stage": stage, "apis": ["custom"], "nameByLocale": {"fr-FR": nom}}


def modele(contenu=MODELE, etag=ETAG):
    return {"body": {"interactionModel": contenu}, "headers": {"etag": etag}}


def statut(valeur="SUCCEEDED"):
    return {"body": {"interactionModel": {"fr-FR": {"lastUpdateRequest": {"status": valeur}}}}}


class TestAssistantAlexa(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Commande réelle interdite")))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.racine))
        self.config = self.racine / ".ask" / "cli_config"
        self.config.parent.mkdir()
        self.config.write_text('{"profiles":{"studio-maison":{"token":"confidentiel"}}}', encoding="utf-8")
        self.ask = self.enterContext(patch.object(app, "ask"))
        self.doc = {"apis": {"custom": {"endpoint": SERVICE}},
                    "publishingInformation": {"locales": {"fr-FR": {"name": "Studio Maison"}}}}
        self.manifeste = self.enterContext(patch.object(app, "manifeste", return_value=(self.doc, ETAG)))
        self.enterContext(patch.object(app.time, "sleep"))

    def executer(self, action, skill=""):
        resultat = app.executer({"action": action, "skill": skill})
        self.assertEqual(set(resultat), {"ok", "message", "autorise", "skill", "console"})
        self.assertNotIn("confidentiel", json.dumps(resultat))
        return resultat

    def test_absence_profil_et_demandes_invalides(self):
        self.assertFalse(self.executer("configurer", "confidentiel")["ok"])
        self.assertFalse(self.executer("publier")["ok"])
        for contenu in ("", '{"profiles":{"autre":{}}}', '{"profiles":[]}', "null"):
            self.config.write_text(contenu, encoding="utf-8")
            self.assertFalse(self.executer("etat")["autorise"])
            self.assertFalse(self.executer("creer")["console"])
        self.ask.assert_not_called()
        self.manifeste.assert_not_called()

    def test_creation_guidee_apres_liste_complete(self):
        self.ask.return_value = {"skills": [ligne(nom="Une autre skill")]}
        self.assertFalse(self.executer("etat")["console"])
        self.assertTrue(self.executer("creer")["console"])
        self.assertFalse(self.executer("configurer")["ok"])
        for appel in self.ask.call_args_list:
            self.assertEqual(appel, call(None, "list-skills-for-vendor", "--max-results", "50"))
        self.manifeste.assert_not_called()

    def test_recherche_paginee_reutilise_une_skill_existante(self):
        self.ask.side_effect = [{"skills": [], "isTruncated": True, "nextToken": "confidentiel"},
                                {"skills": [ligne(), ligne()], "isTruncated": False}]
        resultat = self.executer("creer")
        self.assertTrue(resultat["ok"])
        self.assertEqual(resultat["skill"], SKILL)
        self.assertFalse(resultat["console"])
        self.assertEqual(self.ask.call_args, call(None, "list-skills-for-vendor", "--next-token", "confidentiel"))
        self.manifeste.assert_not_called()

    def test_ambiguite_pagination_incomplete_et_erreurs(self):
        for page in ({"skills": [ligne(), ligne(AUTRE)]}, {"skills": [ligne(stage="live")]},
                     {"skills": [ligne(nom="studio maison")]}, {"skills": [], "isTruncated": True},
                     {"skills": [], "nextToken": "confidentiel"}, {"erreur": "confidentiel"}):
            self.ask.return_value = page
            resultat = self.executer("creer")
            self.assertFalse(resultat["ok"])
            self.assertFalse(resultat["console"])
        self.ask.side_effect = app.ErreurPC("confidentiel")
        self.assertFalse(self.executer("etat")["ok"])
        self.manifeste.assert_not_called()

    def test_import_sur_brouillon_vierge_et_activation_verifiee(self):
        self.ask.side_effect = [modele(VIDE), {"statusCode": 202}, statut("IN_PROGRESS"),
                                statut(), modele(), {}, {"statusCode": 204}]
        self.assertTrue(self.executer("configurer", SKILL)["ok"])
        self.assertEqual(self.ask.call_args_list[1],
                         call(SKILL, "set-interaction-model", "--locale", "fr-FR", "--interaction-model",
                              "file:" + str(app.MODELE), "--if-match", ETAG, "--full-response"))
        self.assertEqual(self.ask.call_args_list[-2], call(SKILL, "set-skill-enablement", "--full-response"))
        self.assertEqual(self.ask.call_args, call(SKILL, "get-skill-enablement-status", "--full-response"))
        self.assertEqual(self.manifeste.call_count, 2)

    def test_modele_identique_ne_recompile_pas(self):
        self.ask.side_effect = [{"skills": [ligne()]}, modele(), statut(), modele(), {}, {"statusCode": 200}]
        resultat = self.executer("configurer")
        self.assertTrue(resultat["ok"])
        self.assertEqual(resultat["skill"], SKILL)
        self.assertNotIn("set-interaction-model", [c.args[1] for c in self.ask.call_args_list])

    def test_statut_vide_impose_un_essai_et_une_relecture_sans_ecrasement(self):
        self.ask.side_effect = [modele(), {"statusCode": 200, "body": None},
                                {"body": {"selectedIntent": {"name": "ReprendreCuisine"}}},
                                modele(), {"statusCode": 204}, {"statusCode": 204}]
        self.assertTrue(self.executer("configurer", SKILL)["ok"])
        self.assertNotIn("set-interaction-model", [c.args[1] for c in self.ask.call_args_list])
        self.ask.reset_mock()
        self.ask.side_effect = [modele(), {"statusCode": 200},
                                {"body": {"selectedIntent": {"name": "TransfererCuisine"}}}]
        with patch.object(app.time, "monotonic", side_effect=[0, 100]):
            self.assertFalse(self.executer("configurer", SKILL)["ok"])
        self.assertNotIn("set-skill-enablement", [c.args[1] for c in self.ask.call_args_list])

    def test_ne_remplace_jamais_un_modele_personnalise_ou_non_versionne(self):
        for distant in (modele(VIDE, None), modele({"languageModel": {"invocationName": "déjà utilisé",
                         "intents": []}}), modele({"languageModel": {"invocationName": "change me",
                         "intents": [{"name": "HelloWorldIntent", "samples": ["ma commande"]}]}}),
                         modele({**VIDE, "prompts": [{"id": "personnel"}]})):
            self.ask.reset_mock()
            self.ask.return_value = distant
            self.assertFalse(self.executer("configurer", SKILL)["ok"])
            self.ask.assert_called_once_with(SKILL, "get-interaction-model", "--locale", "fr-FR", "--full-response")

    def test_ne_modifie_pas_une_skill_avec_tunnel_ou_autre_langue(self):
        self.doc["apis"]["custom"]["endpoint"] = {"uri": "https://exemple.invalid/confidentiel"}
        self.assertFalse(self.executer("configurer", SKILL)["ok"])
        self.doc["apis"]["custom"]["endpoint"] = SERVICE
        self.doc["publishingInformation"]["locales"]["en-US"] = {}
        self.assertFalse(self.executer("configurer", SKILL)["ok"])
        self.ask.assert_not_called()

    def test_compilation_non_confirmee_interdit_activation(self):
        for suite in ([modele(), statut("FAILED")], [modele(), statut("IN_PROGRESS")],
                      [modele(), statut(), modele(VIDE)]):
            self.ask.reset_mock()
            self.ask.side_effect = suite
            with patch.object(app.time, "monotonic", side_effect=[0, 100]):
                self.assertFalse(self.executer("configurer", SKILL)["ok"])
            self.assertNotIn("set-skill-enablement", [c.args[1] for c in self.ask.call_args_list])

    def test_une_seule_ligne_utf8_et_aucun_detail_de_compte(self):
        for donnees in (b'{', b'{"action":"etat"}'):
            entree = Mock(buffer=BytesIO(donnees))
            sortie = Mock(buffer=BytesIO())
            self.ask.side_effect = app.ErreurPC("confidentiel")
            with patch.object(app.sys, "stdin", entree), patch.object(app.sys, "stdout", sortie):
                app.main()
            lignes = sortie.buffer.getvalue().decode("utf-8").splitlines()
            self.assertEqual(len(lignes), 1)
            self.assertFalse(json.loads(lignes[0])["ok"])
            self.assertNotIn("confidentiel", lignes[0])


if __name__ == "__main__":
    unittest.main()
