"""Vérifications des chemins de l’application sans programme installé ni compte."""
import io
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout

import alexa_console
import alexa_pc
import connexion_pc
import console_pc
import sendspin_pc


class TestRuntimePC(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.appeler = self.enterContext(patch("subprocess.run", side_effect=AssertionError("Processus interdit")))
        self.lancer = self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("Processus interdit")))
        self.which = self.enterContext(patch("shutil.which", return_value=None))
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.runtime = base / "Studio Maison" / "runtime"
        self.outils = self.runtime / "alexa"
        self.node = self.runtime / "node" / "node.exe"
        self.cli = self.outils / "outils" / "node_modules" / "ask-cli" / "dist" / "bin" / "ask.js"
        local = base / "Profil privé"
        self.profil = local / "StudioMaison" / "Alexa"
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(local), "PATH": ""}))
        self.enterContext(patch.object(connexion_pc, "RUNTIME", self.runtime))

    def fichier(self, chemin):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.touch()

    def test_sans_runtime_conserver_la_configuration_de_developpement(self):
        self.which.return_value = "node-du-système"
        self.assertEqual(connexion_pc.node_pc(), "node-du-système")
        self.assertEqual(connexion_pc.runtime_alexa(), self.profil)
        self.assertFalse(self.runtime.exists())

    def test_installation_incomplete_ne_cherche_pas_de_ressources_externes(self):
        self.fichier(self.cli)
        self.which.return_value = "ne-pas-lancer"
        self.assertIsNone(connexion_pc.node_pc())
        with self.assertRaises(connexion_pc.ErreurPC):
            console_pc.ask("skill-fictive", "get-skill-manifest")
        with self.assertRaises(ValueError):
            alexa_console.profiler("amzn1.ask.skill.exemple")
        self.which.assert_not_called()
        self.appeler.assert_not_called()

    def test_ask_utilise_node_prive_et_separe_les_donnees_de_session(self):
        self.fichier(self.node)
        self.fichier(self.cli)
        self.appeler.side_effect = [subprocess.CompletedProcess([], 0, stdout=b"{}")] * 2
        self.assertEqual(connexion_pc.runtime_alexa(), self.outils)
        console_pc.ask("skill-fictive", "get-skill-manifest")
        args, kwargs = self.appeler.call_args
        self.assertEqual(args[0][:4], [str(self.node), str(self.cli), "smapi", "get-skill-manifest"])
        self.assertEqual(kwargs["cwd"], self.profil / "pc")
        console_pc.ask(None, "list-skills-for-vendor", "--max-results", "50")
        self.assertEqual(self.appeler.call_args.args[0],
                         [str(self.node), str(self.cli), "smapi", "list-skills-for-vendor",
                          "--profile", "studio-maison", "--max-results", "50"])
        with self.assertRaises(connexion_pc.ErreurPC):
            console_pc.ask(None, "update-skill-manifest")
        self.which.assert_not_called()
        self.assertEqual(self.appeler.call_count, 2)

    def test_profileur_embarque_sans_lanceur_npm(self):
        self.fichier(self.node)
        self.fichier(self.cli)
        self.appeler.side_effect = [subprocess.CompletedProcess([], 0, stdout=b'{"selectedIntent":null}')] * 26
        fichier = alexa_console.profiler("amzn1.ask.skill.exemple")
        self.assertTrue(fichier.is_relative_to(self.profil))
        self.assertEqual(self.appeler.call_args.args[0][:4],
                         [str(self.node), str(self.cli), "smapi", "profile-nlu"])
        self.assertIn("studio-maison", self.appeler.call_args.args[0])
        self.which.assert_not_called()

    def test_session_pythonw_avec_dependances_privees(self):
        self.fichier(self.node)
        self.fichier(self.outils / "pc" / "cloudflared.exe")
        python = self.runtime / "python" / "python.exe"
        self.fichier(python)
        self.enterContext(patch.object(alexa_pc.sys, "executable", str(python.with_name("pythonw.exe"))))
        self.enterContext(patch.object(alexa_pc, "verifier_route"))
        self.enterContext(patch.object(alexa_pc.time, "sleep"))
        self.enterContext(patch.object(alexa_pc, "enregistrer_profil"))
        self.enterContext(patch.object(alexa_pc, "changer_service"))
        self.enterContext(patch.object(alexa_pc, "restaurer"))
        self.enterContext(patch.object(alexa_pc, "_surveiller_tunnel"))
        demarrer = self.enterContext(patch.object(alexa_pc, "_demarrer", side_effect=[
            (Mock(), "1234"), (Mock(), "https://tunnel.invalid")]))
        alexa_pc.session({"skill": "skill-fictive", "compte": "fictif"}, None, Mock(), Mock())
        relais, tunnel = demarrer.call_args_list
        self.assertEqual(relais.args[0][0], str(self.node))
        self.assertEqual(relais.args[1]["STUDIO_PYTHON"], str(python))
        self.assertEqual(relais.args[1]["NODE_PATH"], str(self.outils / "pc" / "node_modules"))
        self.assertEqual(tunnel.args[0][0], str(self.outils / "pc" / "cloudflared.exe"))
        self.which.assert_not_called()

    def test_sendspin_conserve_son_socket_et_son_etat_hors_de_lapplication(self):
        exe = self.outils / "sendspin" / "sendspin-cli.exe"
        self.fichier(exe)
        empreinte = sendspin_pc.hashlib.sha256(b"").hexdigest()
        with patch.object(sendspin_pc, "EMPREINTE", empreinte):
            self.lancer.side_effect = [Mock()]
            sendspin_pc.demarrer("192.168.10.8", "sortie-fictive", Mock())
            self.assertEqual(self.lancer.call_args.args[0][0], str(exe))
            self.assertEqual(self.lancer.call_args.kwargs["cwd"], self.profil / "sendspin")
            with patch.object(subprocess, "check_output", return_value="connected=1") as controle:
                self.assertEqual(sendspin_pc.etat(), {"connected": "1"})
                self.assertEqual(controle.call_args.args[0][0], str(exe))
                self.assertEqual(controle.call_args.kwargs["cwd"], self.profil / "sendspin")
        self.assertTrue((self.profil / "sendspin" / "etat").is_dir())
        self.assertTrue((self.profil / "sendspin" / "lecteur.conf").is_file())
        self.assertEqual(list(exe.parent.iterdir()), [exe])
