"""Vérifier l'association et le retour au manifeste initial sans accéder à Amazon."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

import console_pc as console


SKILL = "amzn1.ask.skill.exemple"
UTILISATEUR = "amzn1.ask.account.fictif"
ORIGINE = {"uri": "arn:aws:lambda:us-east-1:000000000000:function:ReflectorTemplateSkill"}
TUNNEL = {"uri": "https://tunnel.example.invalid/alexa/test", "sslCertificateType": "Wildcard"}
AUTRE = {"uri": "https://autre.example.invalid/skill"}
ETAG = '"revision-fictive"'
LECTURE = call(SKILL, "get-skill-manifest", "--full-response")


def reponse(destination=ORIGINE, nom="Studio Maison", etag=ETAG, regions=None):
    contenu = {
        "publishingInformation": {"locales": {"fr-FR": {"name": nom}}},
        "apis": {"custom": {"endpoint": destination, "interfaces": [{"type": "Exemple"}]}},
    }
    if regions:
        contenu["apis"]["custom"]["regions"] = regions
    return {"body": {"manifest": contenu}, "headers": {"etag": etag}}


def resultat(skill=SKILL, utilisateur=UTILISATEUR):
    systeme = {"application": {"applicationId": skill}, "user": {"userId": utilisateur}}
    invocation = {"invocationRequest": {"body": {"context": {"System": systeme}}}}
    return {"status": "SUCCESSFUL", "result": {"skillExecutionInfo": {"invocations": [invocation]}}}


class TestConsolePC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.execution = self.enterContext(patch.object(console.subprocess, "run",
                                                        side_effect=AssertionError("Lancement réel")))
        self.racine = Path(self.enterContext(TemporaryDirectory())) / "pc"
        self.racine.mkdir()
        self.enterContext(patch.object(console, "dossier_pc", return_value=self.racine))
        self.enterContext(patch.object(console.time, "sleep"))
        self.enregistrer = self.enterContext(patch.object(console, "enregistrer_profil"))
        self.profil = {"skill": SKILL, "origine": ORIGINE, "temporaire": TUNNEL}

    def test_commande_limitee_au_profil_de_developpement(self):
        cli = self.racine.parent / "outils" / "node_modules" / "ask-cli" / "dist" / "bin" / "ask.js"
        cli.parent.mkdir(parents=True)
        cli.touch()
        self.execution.side_effect = [subprocess.CompletedProcess([], 0, stdout=b"{}"),
                                      subprocess.CalledProcessError(1, ["exemple"], stderr=b"confidentiel")]
        with patch.object(console, "node_pc", return_value="node-fictif"), \
                patch.object(console, "script_ask", return_value=cli):
            console.ask(SKILL, "get-skill-manifest")
            args = self.execution.call_args.args[0]
            self.assertEqual(args[args.index("--profile") + 1], "studio-maison")
            self.assertEqual(args[args.index("--stage") + 1], "development")
            self.assertEqual(args[args.index("--skill-id") + 1], SKILL)
            self.assertNotIn("--debug", args)
            with self.assertRaises(console.ErreurPC) as erreur:
                console.ask(SKILL, "get-skill-manifest")
            self.assertNotIn("confidentiel", str(erreur.exception))

    def test_liaison_depuis_simulation_du_bon_compte(self):
        profil = {"skill": SKILL}
        with patch.object(console, "ask", side_effect=[
                reponse(), {"id": "test"}, {"status": "IN_PROGRESS"}, resultat()]) as ask:
            console.associer(profil)
        attente = {"skill": SKILL, "origine": ORIGINE,
                   "compte": hashlib.sha256(UTILISATEUR.encode()).hexdigest()}
        self.enregistrer.assert_called_once_with(attente)
        self.assertEqual(profil, attente)
        suivi = call(SKILL, "get-skill-simulation", "--simulation-id", "test")
        self.assertEqual(ask.call_args_list, [
            LECTURE, call(SKILL, "simulate-skill", "--input-content", "ouvre studio maison",
                          "--device-locale", "fr-FR", "--session-mode", "FORCE_NEW_SESSION"),
            suivi, suivi])

    def test_refus_autre_deploiement_ou_version_absente(self):
        for faux in (reponse(nom="Une autre skill"), reponse(regions={"EU": {}}),
                     reponse(etag=""), reponse(AUTRE)):
            with self.subTest(faux=faux), patch.object(console, "ask", return_value=faux) as ask:
                with self.assertRaises(console.ErreurPC):
                    console.associer({"skill": SKILL})
                self.assertEqual(ask.call_args_list, [LECTURE])
        self.enregistrer.assert_not_called()

    def test_routage_exige_la_nouvelle_url_et_la_bonne_reponse(self):
        profil = dict(self.profil, compte="compte-verifie")
        pour_essai = {"invocationRequest": {"endpoint": TUNNEL["uri"]},
                      "invocationResponse": {"body": {"response": {"outputSpeech":
                          {"text": "Studio Maison est prêt. Dites une commande."}}}}}
        with patch.object(console, "_simuler_ouverture") as sonde:
            sonde.return_value = (pour_essai, "compte-verifie")
            self.assertTrue(console.verifier_routage(profil))
            sonde.return_value = (pour_essai, "autre")
            self.assertFalse(console.verifier_routage(profil))
            sonde.return_value = (pour_essai, "compte-verifie")
            pour_essai["invocationRequest"]["endpoint"] = AUTRE["uri"]
            self.assertFalse(console.verifier_routage(profil))
            pour_essai["invocationRequest"]["endpoint"] = TUNNEL["uri"]
            pour_essai.pop("invocationResponse")
            self.assertFalse(console.verifier_routage(profil))

    def test_refus_simulation_non_concluante_ou_mauvaise_identite(self):
        for faux in (resultat(skill="amzn1.ask.skill.autre"), resultat(utilisateur=""),
                     {"status": "FAILED"}, resultat(utilisateur="identite-invalide")):
            profil = {"skill": SKILL}
            with self.subTest(faux=faux), patch.object(console, "ask", side_effect=[
                    reponse(), {"id": "test"}, faux]), self.assertRaises(console.ErreurPC):
                console.associer(profil)
            self.assertEqual(profil, {"skill": SKILL})
        self.enregistrer.assert_not_called()

    def test_modification_conditionnelle_preserve_le_reste_et_relit(self):
        lectures = iter([reponse(), reponse(), reponse(TUNNEL, etag="nouvelle-revision")])
        mises_a_jour = []

        def simuler(skill, action, *options):
            self.assertEqual(skill, SKILL)
            if action == "get-skill-manifest":
                return next(lectures)
            self.assertEqual(action, "update-skill-manifest")
            self.assertEqual(options[options.index("--if-match") + 1], ETAG)
            fichier = options[options.index("--manifest") + 1]
            self.assertTrue(fichier.startswith("file:"))
            contenu = json.loads((self.racine / fichier.removeprefix("file:")).read_text(encoding="utf-8"))
            mises_a_jour.append(contenu)

        with patch.object(console, "ask", side_effect=simuler) as ask:
            console.changer_service(self.profil, TUNNEL)
        self.assertEqual(mises_a_jour, [reponse(TUNNEL)["body"]])
        self.assertEqual(ask.call_args_list[-2:], [LECTURE, LECTURE])
        self.assertEqual(list(self.racine.iterdir()), [])

    def test_restauration_conserve_une_destination_modifiee_ailleurs(self):
        with patch.object(console, "ask", return_value=reponse(AUTRE)) as ask:
            with self.assertRaises(console.ErreurPC):
                console.restaurer(self.profil)
        self.assertEqual(ask.call_args_list, [LECTURE])
        self.assertEqual(self.profil["temporaire"], TUNNEL)
        self.enregistrer.assert_not_called()

    def test_restauration_confirmee_et_idempotente(self):
        with patch.object(console, "ask", side_effect=[reponse(TUNNEL), {}, reponse()]) as ask:
            console.restaurer(self.profil)
            console.restaurer(self.profil)
        self.assertEqual(ask.call_count, 3)
        self.assertEqual(ask.call_args_list[-1], LECTURE)
        self.assertNotIn("temporaire", self.profil)
        self.enregistrer.assert_called_once_with({"skill": SKILL, "origine": ORIGINE})

    def test_restauration_non_confirmee_reste_recuperable(self):
        for suite in ([reponse(TUNNEL), console.ErreurPC("Conflit de version")],
                      [reponse(TUNNEL), {}] + [reponse(TUNNEL) for _ in range(5)]):
            with self.subTest(suite=suite), patch.object(console, "ask", side_effect=suite):
                with self.assertRaises(console.ErreurPC):
                    console.restaurer(self.profil)
            self.assertEqual(self.profil["temporaire"], TUNNEL)
            self.assertEqual(list(self.racine.iterdir()), [])
        self.enregistrer.assert_not_called()
