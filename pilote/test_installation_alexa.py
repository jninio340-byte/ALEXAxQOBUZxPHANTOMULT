"""Vendeur, manifeste et compte de développement entièrement simulés."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import assistant_alexa as assistant
import installation_alexa as app
import preuve_alexa
from connexion_pc import ErreurPC
from test_assistant_alexa import AUTRE, ETAG, MODELE, SERVICE, SKILL, VIDE, ligne, modele, statut


VENDEUR = "vendeur-fictif"


def incident(code=None, endpoint=False):
    erreur = ErreurPC("retour-confidentiel")
    erreur.status_code, erreur.endpoint_manquant = code, endpoint
    return erreur


class InstallationAlexa(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Commande réelle")))
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        for module in (assistant, app, preuve_alexa):
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.racine))
        if os.name != "nt":
            for module in (app, preuve_alexa):
                self.enterContext(patch.object(module, "_dpapi", side_effect=lambda d, _: d[::-1]))
        for module in (assistant, app):
            self.enterContext(patch.object(module, "manifeste", side_effect=self.manifeste))
            self.enterContext(patch.object(module, "ask", side_effect=self.amazon))
        self.enterContext(patch.object(assistant.time, "sleep"))
        self.profil_present = self.enterContext(patch.object(assistant, "profil_present", return_value=True))
        self.enterContext(patch.object(app, "charger_profil", side_effect=lambda: self.profil.copy()))
        self.sauver = self.enterContext(patch.object(assistant, "enregistrer_profil",
                                                   side_effect=lambda profil: self.profil.update(profil)))
        self.profil = dict(skill=SKILL, serveur="serveur-prive", jeton="jeton-prive",
                           lecteur="lecteur-prive", compte="compte-prive")
        self.vendeurs = [dict(id=VENDEUR)]
        self.liste = []
        self.doc = None
        self.modele = None
        self.active = False
        self.compilation = "SUCCEEDED"
        self.etag = ETAG
        self.ordres = []
        self.defaillance = {}
        self.perte = False
        self.fichier = None

    def foyer(self):
        (self.racine / "lecteur.dpapi").touch()

    def existante(self):
        self.liste = [ligne()]
        self.doc = app._demande(VENDEUR, "fictif")["manifest"]
        self.doc["apis"]["custom"]["endpoint"] = deepcopy(SERVICE)
        self.modele = deepcopy(MODELE)

    def manifeste(self, skill):
        self.assertEqual(skill, SKILL)
        if self.doc is None:
            raise incident(404)
        return deepcopy(self.doc), ETAG

    def amazon(self, skill, action, *options):
        self.ordres.append(action)
        if action in self.defaillance:
            raise self.defaillance[action]
        if action == "get-vendor-list":
            self.assertIsNone(skill)
            return dict(vendors=self.vendeurs)
        if action == "list-skills-for-vendor":
            self.assertIsNone(skill)
            return dict(skills=self.liste)
        if action == "create-skill-for-vendor":
            self.assertIsNone(skill)
            self.assertFalse(self.liste)
            self.assertIn("--full-response", options)
            self.fichier = Path(options[options.index("--manifest") + 1].removeprefix("file:"))
            self.assertEqual(self.fichier.parent, self.racine)
            post = json.loads(self.fichier.read_bytes())
            self.assertEqual(post["vendorId"], VENDEUR)
            self.doc = post["manifest"]
            self.assertEqual(self.doc["apis"], {"custom": {"interfaces": []}})
            self.assertEqual(set(self.doc["publishingInformation"]["locales"]), {"fr-FR"})
            self.assertNotIn("https:", json.dumps(self.doc))
            self.liste = [ligne()]
            if self.perte:
                raise incident()
            return dict(statusCode=202, body=dict(skillId=SKILL))
        self.assertEqual(skill, SKILL)
        if action == "get-interaction-model":
            if self.modele is None:
                raise incident(404)
            return modele(self.modele, self.etag)
        if action == "set-interaction-model":
            chemin = Path(options[options.index("--interaction-model") + 1].removeprefix("file:"))
            if self.modele is not None:
                self.assertEqual(options[options.index("--if-match") + 1], ETAG)
            else:
                self.assertTrue(preuve_alexa.creation_locale(SKILL, VENDEUR))
            self.modele = json.loads(chemin.read_bytes())["interactionModel"]
            self.compilation = "SUCCEEDED"
            return dict(statusCode=202)
        if action == "get-skill-status":
            return statut(self.compilation)
        if action == "set-skill-enablement":
            self.assertEqual(self.compilation, "SUCCEEDED")
            self.active = True
            return dict(statusCode=204)
        if action == "get-skill-enablement-status":
            if not self.active:
                raise incident(404)
            return dict(statusCode=204)
        if action == "delete-skill-enablement":
            self.active = False
            return dict(statusCode=204)
        raise AssertionError(action)

    def envoyer(self, action="installer_alexa", skill=""):
        retour = app.executer(dict(action=action, skill=skill))
        for secret in ("retour-confidentiel", VENDEUR, "jeton-prive", "serveur-prive",
                       "compte-prive", "lecteur-prive", "testingInstructions"):
            self.assertNotIn(secret, json.dumps(retour))
        self.assertLessEqual(len(retour["controles"]), 6)
        return retour

    def test_creation_activation_et_relecture_sans_doublon(self):
        retour = self.envoyer()
        self.assertTrue(retour["ok"] and retour["geree"] and retour["active"], retour)
        self.assertEqual(retour["skill"], SKILL)
        self.assertTrue(preuve_alexa.creation_locale(SKILL, VENDEUR))
        self.assertFalse(self.fichier.exists())
        self.assertTrue(self.envoyer()["ok"])
        self.assertEqual(self.ordres.count("create-skill-for-vendor"), 1)
        self.assertEqual(self.ordres.count("set-interaction-model"), 1)
        self.assertNotIn("delete-skill-enablement", self.ordres)

    def test_reponse_perdue_retrouve_seulement_sa_propre_creation(self):
        self.perte = True
        self.assertFalse(self.envoyer()["ok"])
        self.assertFalse(self.fichier.exists())
        self.liste = []
        self.assertFalse(self.envoyer()["ok"])
        self.liste = [ligne()]
        instructions = self.doc["publishingInformation"].pop("testingInstructions")
        self.assertFalse(self.envoyer()["ok"])
        self.assertFalse(preuve_alexa.creation_locale(SKILL))
        self.doc["publishingInformation"]["testingInstructions"] = instructions
        self.assertTrue(self.envoyer()["ok"])
        self.assertEqual(self.ordres.count("create-skill-for-vendor"), 1)
        self.assertTrue(preuve_alexa.creation_locale(SKILL))

    def test_refus_amazon_sans_acces_controle_et_sans_creation_involontaire(self):
        self.profil_present.return_value = False
        self.assertFalse(self.envoyer()["autorise"])
        self.assertFalse(self.ordres)
        self.profil_present.return_value = True
        for vendeurs in ([], [dict(id=VENDEUR), dict(id="autre")], [dict(id="")]):
            self.vendeurs = vendeurs
            self.assertFalse(self.envoyer()["ok"])
        self.vendeurs = [dict(id=VENDEUR)]
        for action in ("reparer_alexa", "retirer_alexa", "diagnostic_alexa"):
            self.assertFalse(self.envoyer(action)["ok"])
        self.assertFalse(self.envoyer(skill=SKILL)["ok"])
        self.assertNotIn("create-skill-for-vendor", self.ordres)
        for code in (401, 403):
            self.defaillance["get-vendor-list"] = incident(code)
            r = self.envoyer()
            self.assertFalse(r["autorise"] or r["ok"])
        self.defaillance = {"create-skill-for-vendor": incident(400)}
        self.assertTrue(self.envoyer()["console"])
        self.assertIsNone(app._tentative(VENDEUR))

    def test_reparation_relance_un_echec_connu_avec_preuve_de_version(self):
        self.existante()
        self.compilation = "FAILED"
        for etag in (None, "", "*", "  "):
            self.etag = etag
            self.assertFalse(self.envoyer("reparer_alexa")["ok"])
        self.assertNotIn("set-interaction-model", self.ordres)
        self.etag = ETAG
        self.assertTrue(self.envoyer("reparer_alexa")["active"])
        self.assertEqual(self.ordres.count("set-interaction-model"), 1)
        self.assertTrue(self.envoyer("reparer_alexa")["active"])
        self.assertEqual(self.ordres.count("set-interaction-model"), 1)

    def test_rien_sur_homonyme_autre_langue_live_ou_liste_incomplete(self):
        for liste in ([ligne(), ligne(AUTRE)], [ligne(stage="live")], [ligne(nom="Studio  Maison")],
                      [dict(ligne(), nameByLocale={"en-US": "Studio Maison", "fr-FR": "Studio Maison"})],
                      [dict(ligne(), nameByLocale={})], [{"nameByLocale": None}]):
            self.liste = liste
            self.assertFalse(self.envoyer()["ok"])
        self.assertFalse(set(self.ordres) - {"get-vendor-list", "list-skills-for-vendor"})

    def test_reutilise_brouillon_de_demonstration_et_repare_profil_associe(self):
        self.existante()
        self.modele = deepcopy(VIDE)
        self.assertTrue(self.envoyer()["active"])
        self.assertNotIn("create-skill-for-vendor", self.ordres)
        self.foyer()
        self.assertTrue(self.envoyer("reparer_alexa", SKILL)["active"])
        self.assertEqual(self.profil["zones_alexa"], ["Salon"])
        self.assertIn("modele_alexa", self.profil)
        self.assertTrue(self.envoyer("diagnostic_alexa")["ok"])

    def test_diagnostic_en_lecture_seule_avec_relais_du_foyer(self):
        self.existante()
        self.foyer()
        self.active = True
        self.profil["temporaire"] = dict(uri="https://exemple.invalid/foyer")
        self.doc["apis"]["custom"]["endpoint"] = self.profil["temporaire"]
        resultat = self.envoyer("diagnostic_alexa")
        self.assertTrue(resultat["geree"] and resultat["ok"] and resultat["active"])
        self.assertFalse(self.envoyer("reparer_alexa")["ok"])
        self.assertFalse(self.envoyer("retirer_alexa")["ok"])
        self.assertTrue(all(x.startswith(("get-", "list-")) for x in self.ordres))
        self.sauver.assert_not_called()

    def test_retrait_identifie_desactive_les_tests_sans_effacer_le_brouillon(self):
        self.existante()
        self.active = True
        self.assertFalse(self.envoyer("retirer_alexa", SKILL)["ok"])
        self.foyer()
        self.assertFalse(self.envoyer("retirer_alexa", AUTRE)["ok"])
        self.defaillance["get-skill-enablement-status"] = incident(403)
        self.assertFalse(self.envoyer("retirer_alexa", SKILL)["ok"])
        self.assertNotIn("delete-skill-enablement", self.ordres)
        self.defaillance.clear()
        for _ in range(2):
            r = self.envoyer("retirer_alexa", SKILL)
            self.assertTrue(r["ok"], r)
            self.assertFalse(r["active"])
        self.assertEqual(self.ordres.count("delete-skill-enablement"), 1)
        self.assertNotIn("delete-skill", self.ordres)
        self.assertEqual(self.modele, MODELE)

    def test_aucun_ecrasement_de_modele_ou_destination_non_reconnue(self):
        self.existante()
        self.foyer()
        self.active = True
        self.doc["apis"]["custom"].pop("endpoint")
        self.assertFalse(self.envoyer()["ok"])
        self.doc["apis"]["custom"]["endpoint"] = {"uri": "https://exemple.invalid"}
        self.assertFalse(self.envoyer()["ok"])
        self.doc["apis"]["custom"]["endpoint"] = SERVICE
        self.modele = {"languageModel": {"invocationName":"personnalisee", "intents":[]}}
        for action in ("installer_alexa", "reparer_alexa", "retirer_alexa"):
            self.assertFalse(self.envoyer(action)["ok"])
        self.assertTrue(all(x.startswith(("get-", "list-")) for x in self.ordres))

    def test_report_activation_seulement_sur_erreur_confirmee_endpoint_manquant(self):
        self.defaillance["set-skill-enablement"] = incident(400, True)
        resultat = self.envoyer()
        self.assertTrue(resultat["differee"] and resultat["ok"], resultat)
        self.assertFalse(resultat["active"])
        for code, endpoint in ((403, False), (400, False), (429, True)):
            self.defaillance["set-skill-enablement"] = incident(code, endpoint)
            r = self.envoyer()
            self.assertFalse(r["ok"] or r["differee"] or r["active"])
        self.assertFalse(self.active)

    def test_lecture_absente_et_operation_non_confirmee_n_autorisent_pas_d_ecriture(self):
        self.existante()
        self.defaillance["get-interaction-model"] = incident(403)
        self.assertFalse(self.envoyer()["ok"])
        self.defaillance.clear()
        self.modele = None
        self.assertFalse(self.envoyer()["ok"])
        self.assertNotIn("set-interaction-model", self.ordres)
        self.modele = MODELE
        self.compilation = "FAILED"
        self.assertFalse(self.envoyer()["ok"])
        self.assertNotIn("set-skill-enablement", self.ordres)


if __name__ == "__main__":
    unittest.main()
