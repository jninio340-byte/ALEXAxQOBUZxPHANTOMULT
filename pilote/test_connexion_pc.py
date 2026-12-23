"""Transport Music Assistant simulé et autorisation fictive en boucle locale."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from http.client import HTTPConnection, HTTPException
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

import connexion_pc as pc


IP = "192.168.10.8"
JETON = "session-fictive-de-test"
AUTORISATION = f"http://{IP}/auth/authorize?state=etat-fictif"


class TestTransportPC(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.http = self.enterContext(patch.object(pc, "HTTPConnection"))
        self.connexion = self.http.return_value
        self.reponse = self.connexion.getresponse.return_value
        self.reponse.status = 200
        self.reponse.read.return_value = b""

    def test_api_post_avec_et_sans_session(self):
        self.reponse.read.return_value = b'[{"provider":"sendspin"}]'
        api = pc.MusicAssistant(IP, JETON)
        self.assertEqual(api("players/all", provider_filter="sendspin"), [{"provider": "sendspin"}])
        self.assertEqual(self.http.call_args.args, (IP, 8095))
        self.assertGreater(self.http.call_args.kwargs["timeout"], 0)
        methode, chemin, corps, entetes = self.connexion.request.call_args.args
        self.assertEqual((methode, chemin), ("POST", "/api"))
        self.assertEqual(entetes["Authorization"], "Bearer " + JETON)
        self.assertEqual(entetes["Content-Type"], "application/json")
        donnees = json.loads(corps)
        self.assertTrue(donnees.pop("message_id"))
        self.assertEqual(donnees, {"command": "players/all", "args": {"provider_filter": "sendspin"}})
        self.connexion.close.assert_called_once()
        self.reponse.read.return_value = b""
        self.assertIsNone(pc.MusicAssistant(IP)("auth/providers"))
        self.assertNotIn("Authorization", self.connexion.request.call_args.args[3])

    def test_identite_de_la_vm_avant_envoi_du_jeton(self):
        self.reponse.read.return_value = b'{"server_id":"instance-a"}'
        api = pc.MusicAssistant(IP, JETON)
        self.assertEqual(api.verifier_serveur("instance-a"), "instance-a")
        self.connexion.request.assert_called_once_with("GET", "/info")
        with self.assertRaises(pc.ErreurPC):
            api.verifier_serveur("instance-b")
        self.assertEqual(self.connexion.request.call_args.args, ("GET", "/info"))

    def test_erreurs_sans_fuite_redirection_ni_repetition(self):
        for statut, contenu in ((302, b""), (401, b""), (403, b""), (500, b""),
                                (200, b'{"error_code":7,"message":"session-fictive-de-test"}'),
                                (200, JETON.encode()), (200, b"x" * (4 * 1024 * 1024 + 1)),
                                (200, HTTPException(JETON)), (200, TimeoutError(JETON))):
            with self.subTest(statut=statut, type_reponse=type(contenu)):
                self.http.reset_mock()
                self.reponse.status = statut
                self.reponse.read.side_effect = [contenu]
                with self.assertRaises(pc.ErreurPC) as erreur:
                    pc.MusicAssistant(IP, JETON)("players/all")
                self.assertNotIn(JETON, str(erreur.exception))
                self.http.assert_called_once()
                self.connexion.request.assert_called_once()
                self.connexion.close.assert_called_once()

    def test_adresses_et_delai_avant_connexion(self):
        for ip in ("10.0.0.1", "172.16.0.1", "172.31.255.254", IP):
            self.assertEqual(pc.adresse_privee(ip), ip)
        for ip in ("127.0.0.1", "172.15.0.1", "172.32.0.1", "169.254.169.254",
                   "192.0.2.1", "::1", "localhost", "10.0.0.1:8095"):
            with self.subTest(ip=ip), self.assertRaises((pc.ErreurPC, ValueError)):
                pc.MusicAssistant(ip, JETON)("players/all")
        with self.assertRaises(pc.ErreurPC):
            pc.MusicAssistant(IP, JETON, delai=0)("players/all")
        self.http.assert_not_called()

    def test_seule_la_reponse_apres_envoi_peut_depasser_six_secondes(self):
        ordre = []
        self.connexion.request.side_effect = lambda *a: ordre.append("post")
        self.connexion.getresponse.side_effect = lambda: ordre.append("attente") or self.reponse
        api = pc.MusicAssistant(IP, JETON, lecture_envoyee=lambda: ordre.append("signal"))
        api("music/search")
        api("player_queues/play_media", option="add")
        api("player_queues/pause")
        self.connexion.sock.settimeout.assert_not_called()
        self.assertNotIn("signal", ordre)
        ordre.clear()
        with patch.object(pc, "dossier_pc", side_effect=AssertionError("Diagnostic inutile")):
            api("player_queues/play_media", option="replace")
        self.assertEqual(ordre, ["post", "signal", "attente"])
        self.assertLessEqual(self.http.call_args.kwargs["timeout"], 6)
        self.assertGreater(self.connexion.sock.settimeout.call_args.args[0], 6)
        self.assertLessEqual(self.connexion.sock.settimeout.call_args.args[0], 16)

    def test_echec_avant_envoi_sans_signal_ni_repetition(self):
        signal = Mock()
        self.connexion.request.side_effect = TimeoutError(JETON)
        with patch.object(pc, "dossier_pc", side_effect=PermissionError), self.assertRaisesRegex(
                pc.ErreurPC, "tarde à répondre"):
            pc.MusicAssistant(IP, JETON, lecture_envoyee=signal)("player_queues/play_media", option="replace")
        signal.assert_not_called()
        self.connexion.request.assert_called_once()
        self.connexion.getresponse.assert_not_called()
        self.connexion.close.assert_called_once()

    def test_erreurs_distinctes_et_diagnostic_minimal_sur_une_seule_demande(self):
        signal = Mock()
        with TemporaryDirectory() as d, patch.object(pc, "dossier_pc", return_value=Path(d)):
            for commande, erreur, texte, bilan, fois in (
                    ("music/search", TimeoutError(JETON), "recherche Qobuz", "delai", 0),
                    ("player_queues/play_media", TimeoutError(JETON), "pas encore confirmée", "delai", 1),
                    ("player_queues/play_media", HTTPException(JETON), "après envoi", "connexion", 1),
                    ("player_queues/play_media", ValueError(JETON), "illisible", "reponse_invalide", 1)):
                self.connexion.reset_mock()
                signal.reset_mock()
                self.connexion.getresponse.side_effect = erreur
                api = pc.MusicAssistant(IP, JETON, lecture_envoyee=signal)
                with self.assertRaisesRegex(pc.ErreurPC, texte) as exc:
                    api(commande, media="non-public", queue_id="chambre-fictive", option="replace")
                self.assertNotIn(JETON, str(exc.exception))
                self.assertEqual(signal.call_count, fois)
                self.connexion.request.assert_called_once()
                self.assertEqual(len(list(Path(d).iterdir())), 1)
                trace = json.loads((Path(d) / "delai-lecture.json").read_text())
                self.assertIsInstance(trace.pop("duree_ms"), int)
                self.assertEqual(trace, dict(operation="lecture" if fois else "recherche",
                                              bilan=bilan, etape="attente"))

    def test_lecture_lente_confirmee_un_seul_envoi(self):
        with TemporaryDirectory() as d, patch.object(pc, "dossier_pc", return_value=Path(d)), \
                patch.object(pc.time, "monotonic", side_effect=[0, 1, 1.1, 9]):
            signal = Mock()
            api = pc.MusicAssistant(IP, JETON, lecture_envoyee=signal)
            api("player_queues/play_media", option="replace")
            signal.assert_called_once_with()
            self.connexion.request.assert_called_once()
            trace = json.loads((Path(d) / "delai-lecture.json").read_text())
            self.assertEqual(trace["duree_ms"], 8000)
            self.assertEqual(trace["bilan"], "ok")


class TestAutorisationPC(unittest.TestCase):
    def setUp(self):
        self.api = self.enterContext(patch.object(pc, "MusicAssistant")).return_value
        self.ouvrir = self.enterContext(patch.object(pc.webbrowser, "open"))
        self.sortie = self.enterContext(redirect_stdout(io.StringIO()))
        self.erreurs = self.enterContext(redirect_stderr(io.StringIO()))

    def test_refus_serveur_ou_lien_inattendu(self):
        for lien in (None, "http://example.invalid/auth/authorize", "http://192.168.10.9/auth/authorize",
                     f"http://utilisateur@{IP}/auth/authorize", f"http://{IP}:8095/auth/authorize",
                     f"http://{IP}/autre", f"ftp://{IP}/auth/authorize"):
            self.api.return_value = {"authorization_url": lien}
            with self.subTest(lien=lien), self.assertRaises(pc.ErreurPC):
                pc.autoriser(IP)
        self.ouvrir.assert_not_called()

    def test_retour_local_sans_journal_ni_reflet_du_code(self):
        self.api.return_value = {"authorization_url": AUTORISATION}
        requetes = []

        def simuler_navigateur(lien):
            self.assertEqual(lien, AUTORISATION)
            self.assertEqual(self.api.call_args.args, ("auth/authorization_url",))
            self.assertEqual(self.api.call_args.kwargs["provider_id"], "homeassistant")
            retour = urlsplit(self.api.call_args.kwargs["return_url"])
            self.assertEqual((retour.scheme, retour.hostname), ("http", "127.0.0.1"))
            self.assertTrue(retour.port and retour.path.strip("/"))
            requetes.append(execution.submit(verifier_retours, retour))
            return True

        def verifier_retours(retour):
            bon_code = "?code=" + JETON
            for hote, chemin, statut in (
                ("example.invalid", retour.path + bon_code, 400),
                (retour.netloc, "/autre" + bon_code, 400),
                (retour.netloc, retour.path, 400),
                (retour.netloc, retour.path + "?code=court", 400),
                (retour.netloc, retour.path + bon_code + "&code=autre", 400),
                (retour.netloc, retour.path + bon_code + "&code=", 400),
                (retour.netloc, retour.path + bon_code + "%0A", 400),
                (retour.netloc, retour.path + bon_code, 200),
            ):
                client = HTTPConnection("127.0.0.1", retour.port, timeout=2)
                try:
                    client.request("GET", chemin, headers={"Host": hote})
                    reponse = client.getresponse()
                    self.assertEqual(reponse.status, statut)
                    self.assertNotIn(JETON.encode(), reponse.read())
                    if statut == 200:
                        self.assertEqual(reponse.getheader("Cache-Control"), "no-store")
                        self.assertEqual(reponse.getheader("Referrer-Policy"), "no-referrer")
                finally:
                    client.close()

        self.ouvrir.side_effect = simuler_navigateur
        # Borner aussi l’attente si le navigateur simulé échoue avant le dernier retour.
        with ThreadPoolExecutor(max_workers=1) as execution, patch.object(pc, "time") as horloge:
            horloge.monotonic.side_effect = range(0, 360, 30)
            self.assertEqual(pc.autoriser(IP), JETON)
            requetes[0].result(timeout=3)
        for flux in (self.sortie, self.erreurs):
            self.assertNotIn(JETON, flux.getvalue())
            self.assertNotIn(AUTORISATION, flux.getvalue())

    def test_navigateur_indisponible_ou_autorisation_expiree(self):
        self.api.return_value = {"authorization_url": AUTORISATION}
        self.ouvrir.return_value = False
        with self.assertRaises(pc.ErreurPC):
            pc.autoriser(IP)
        self.ouvrir.return_value = True
        with patch.object(pc, "time") as horloge, self.assertRaises(pc.ErreurPC):
            horloge.monotonic.side_effect = (0, 301)
            pc.autoriser(IP)


class TestProfilPC(unittest.TestCase):
    def setUp(self):
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.racine)}))

    def test_refus_dans_un_depot(self):
        (self.racine / ".git").mkdir()
        with self.assertRaises(pc.ErreurPC):
            pc.dossier_pc()
        self.assertFalse((self.racine / "StudioMaison").exists())

    @unittest.skipUnless(os.name == "nt", "DPAPI requiert Windows")
    def test_chiffrement_et_remplacement_de_donnees_fictives(self):
        with self.assertRaises(pc.ErreurPC):
            pc.charger_profil()
        for numero in (1, 2):
            profil = {"jeton": JETON, "adresse": IP, "numero": numero}
            pc.enregistrer_profil(profil)
            self.assertEqual(pc.charger_profil(), profil)
            fichier, = pc.dossier_pc().iterdir()
            self.assertNotIn(JETON.encode(), fichier.read_bytes())


if __name__ == "__main__":
    unittest.main()
