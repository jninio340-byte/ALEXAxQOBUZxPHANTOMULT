"""Domaine et compte de démonstration. Pas de connexion au foyer ni à Cloudflare."""
from base64 import b64encode
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import alexa_pc as pc
import console_pc as console
import tunnel_pc as tunnel


HOTE = "alexa.example.org"
ROUTE = "f" * 48
URL = "https://" + HOTE + "/alexa/" + ROUTE
JETON = b64encode(json.dumps({
    "a": "a" * 32, "t": "11111111-2222-4333-8444-555555555555",
    "s": b64encode(b"cle-fictive-uniquement-pour-les-tests").decode()
}).encode()).decode()
FIXE = {"hote": HOTE, "jeton": JETON, "route": ROUTE}
CIBLE = {"uri": URL, "sslCertificateType": "Wildcard"}
ORIGINE = {"uri": "arn:aws:lambda:us-east-1:000000000000:function:ReflectorTemplateSkill"}


class TestConfiguration(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.sauver = self.enterContext(patch.object(tunnel, "enregistrer_profil"))
        self.restaurer = self.enterContext(patch.object(tunnel, "restaurer", side_effect=lambda p: p.pop("temporaire")))
        self.profil = {"skill": "fictive"}

    def test_creation_et_relecture_sans_renvoyer_les_secrets(self):
        self.assertEqual(tunnel.etat_tunnel(self.profil), {"fixe": False, "hote": ""})
        resultat = tunnel.configurer_tunnel(self.profil, True, "https://ALEXA.example.org/", JETON)
        self.assertEqual(resultat, {"fixe": True, "hote": HOTE})
        self.assertEqual(tunnel.etat_tunnel(self.profil), resultat)
        self.sauver.assert_called_once_with(self.profil)
        cfg = self.profil["tunnel"]
        self.assertRegex(cfg["route"], r"^[a-f0-9]{48}$")
        self.assertEqual(cfg["jeton"], JETON)
        self.assertEqual(tunnel.configurer_tunnel(self.profil, True, HOTE, ""), resultat)
        self.assertEqual(self.profil["tunnel"], cfg)
        self.sauver.assert_called_once()
        self.restaurer.assert_not_called()

    def test_refus_ou_incoherence_avant_toute_modification(self):
        profil = dict(self.profil, tunnel=FIXE, temporaire=CIBLE)
        for mauvais in ("", None, "http://"+HOTE, HOTE+":1234", HOTE+"/page", "localhost",
                        "127.0.0.1", "192.168.10.2", "nom.local", "utilisateur@"+HOTE,
                        HOTE+"#test", "fictif.trycloudflare.com", "*.example.org", "maison..org"):
            with self.subTest(hote=mauvais), self.assertRaises(tunnel.ErreurPC):
                tunnel.configurer_tunnel(profil, True, mauvais, JETON)
        for secret in (None, {}, "", "fictif", "cloudflared tunnel run --token "+JETON,
                       b64encode(b'{"a":"incomplet"}').decode(), "a"*8193):
            with self.assertRaises(tunnel.ErreurPC) as erreur:
                tunnel.configurer_tunnel(profil, True, "autre.example.org", secret)
            self.assertNotIn(JETON, str(erreur.exception))
        with self.assertRaises(tunnel.ErreurPC):
            tunnel.configurer_tunnel(profil, "false")
        with self.assertRaises(tunnel.ErreurPC):
            tunnel.tunnel_fixe({"tunnel": {}})
        self.sauver.assert_not_called()
        self.restaurer.assert_not_called()

    def test_changement_de_domaine_puis_retrait(self):
        profil = dict(self.profil, tunnel=FIXE, temporaire=CIBLE)
        tunnel.configurer_tunnel(profil, True, "autre.example.org", JETON)
        self.restaurer.assert_called_once()
        self.assertNotIn("temporaire", profil)
        self.assertNotEqual(profil["tunnel"]["route"], ROUTE)
        tunnel.configurer_tunnel(profil, False)
        self.assertEqual(profil, self.profil)
        self.assertEqual(self.sauver.call_count, 2)

    def test_conflit_amazon_conserve_le_profil_recuperable(self):
        profil = dict(self.profil, tunnel=FIXE, temporaire=CIBLE)
        self.restaurer.side_effect = tunnel.ErreurPC("Conflit de révision")
        with self.assertRaises(tunnel.ErreurPC):
            tunnel.configurer_tunnel(profil, False)
        self.assertEqual(profil["tunnel"], FIXE)
        self.assertEqual(profil["temporaire"], CIBLE)
        self.sauver.assert_not_called()


class TestRelaisNomme(unittest.TestCase):
    def setUp(self):
        self.sortie = self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("Processus interdit")))
        self.enterContext(patch.dict(os.environ, {"TUNNEL_TOKEN": "ancien", "STUDIO_ROUTE": "autre"}))
        self.racine = Path(self.enterContext(TemporaryDirectory())) / "pc"
        self.racine.mkdir()
        (self.racine / "cloudflared.exe").touch()
        for module in (pc, console):
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.racine))
        self.enterContext(patch.object(pc, "runtime_alexa", return_value=self.racine.parent))
        self.enterContext(patch.object(pc, "node_pc", return_value="node-fictif"))
        self.attente = self.enterContext(patch.object(pc.time, "sleep"))
        self.sauver = self.enterContext(patch.object(pc, "enregistrer_profil"))
        self.retour = self.enterContext(patch.object(pc, "restaurer"))
        self.sonde = self.enterContext(patch.object(pc, "_ouvrir_sonde"))
        self.sonde.side_effect = self.rejeter
        self.alexa = self.enterContext(patch.object(console, "ask"))
        self.manifeste = self.enterContext(patch.object(console, "manifeste"))
        self.lancer = self.enterContext(patch.object(pc, "_demarrer"))
        self.relais, self.pont = Mock(), Mock()
        self.relais.poll.return_value = self.pont.poll.return_value = None
        self.lancer.side_effect = [(self.relais, "17831"), (self.pont, None)] * 2
        self.surveiller = self.enterContext(patch.object(pc, "_surveiller_tunnel",
                                                        side_effect=pc.ErreurPC("Interruption simulée")))
        self.profil = {"skill": "fictive", "compte": "fictif", "tunnel": FIXE, "origine": ORIGINE}
        self.supervision = Mock()

    def rejeter(self, demande, delai, marqueur):
        self.assertEqual(demande.data, b"{}")
        self.assertNotIn(marqueur, demande.full_url)
        raise HTTPError(demande.full_url, 400, "Sonde", {"X-Studio-Sonde": marqueur}, None)

    def interruption(self):
        with self.assertRaisesRegex(pc.ErreurPC, "Interruption simulée"):
            pc.session(self.profil, None, Mock(), self.supervision)

    def test_premiere_activation_puis_reprise_sans_reecrire_la_skill(self):
        def reponse(endpoint):
            return ({"apis": {"custom": {"endpoint": endpoint}}}, "revision")

        self.manifeste.side_effect = [reponse(ORIGINE), reponse(CIBLE), reponse(CIBLE)]
        self.interruption()
        self.interruption()
        self.assertEqual(self.profil["temporaire"], CIBLE)
        self.retour.assert_not_called()
        self.sauver.assert_called_once()
        self.alexa.assert_called_once()
        self.assertEqual(self.alexa.call_args.args[1], "update-skill-manifest")
        self.assertEqual(self.supervision.connecte.call_count, 2)
        self.assertEqual(self.sonde.call_count, 4)
        self.attente.assert_not_called()
        self.assertEqual(self.pont.terminate.call_count, 2)
        self.assertEqual(self.relais.terminate.call_count, 2)
        self.assertEqual(self.sonde.call_args_list[0].args[0].full_url, "http://127.0.0.1:17831/alexa/"+ROUTE)
        self.assertEqual(self.sonde.call_args_list[1].args[0].full_url, URL)
        a, b, c, _ = self.lancer.call_args_list
        self.assertEqual(a.args[1]["STUDIO_ROUTE"], c.args[1]["STUDIO_ROUTE"])
        self.assertNotEqual(a.args[1]["STUDIO_SONDE"], c.args[1]["STUDIO_SONDE"])
        self.assertNotIn("TUNNEL_TOKEN", a.args[1])
        self.assertEqual(b.args[1]["TUNNEL_TOKEN"], JETON)
        self.assertEqual(b.args[0][-1], "run")
        self.assertNotIn("--url", b.args[0])
        self.assertNotIn(JETON, repr(b.args[0]))
        self.assertNotIn(JETON, self.sortie.getvalue())
        self.assertNotIn(URL, self.sortie.getvalue())
        self.assertEqual(os.environ["TUNNEL_TOKEN"], "ancien")

    def test_une_reponse_400_etrangere_ne_valide_pas_la_destination(self):
        def mauvais(demande, delai, marqueur):
            if demande.full_url.startswith("http:"):
                return self.rejeter(demande, delai, marqueur)
            raise HTTPError(URL, 400, "Serveur étranger", {"X-Studio-Sonde": "autre"}, None)
        self.sonde.side_effect = mauvais
        with self.assertRaisesRegex(pc.ErreurPC, "route HTTPS"):
            pc.session(self.profil, None, Mock(), self.supervision)
        self.alexa.assert_not_called()
        self.manifeste.assert_not_called()
        self.sauver.assert_not_called()
        self.supervision.connecte.assert_not_called()
        self.relais.terminate.assert_called_once()
        self.pont.terminate.assert_called_once()

    def test_connecteur_en_echec_pas_de_basculement_temporaire(self):
        self.pont.poll.return_value = 1
        with self.assertRaisesRegex(pc.ErreurPC, "jeton Cloudflare"):
            pc.session(self.profil, None, Mock(), self.supervision)
        self.alexa.assert_not_called()
        self.assertEqual(self.lancer.call_count, 2)
        self.sauver.assert_not_called()

    def test_ne_pas_rediriger_la_sonde_vers_un_autre_service(self):
        self.assertIsNone(pc._SansRedirection().redirect_request(None, None, 301, "", {}, "https://exemple.org"))
