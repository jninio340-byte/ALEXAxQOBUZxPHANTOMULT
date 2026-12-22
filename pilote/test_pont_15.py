"""Parcours 1.5 avec réponses HA et SMAPI fictives. Aucun réseau ni compte réel."""
from contextlib import nullcontext
from copy import deepcopy
from email.utils import formatdate
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch

import alexa_pc
import bureau
import console_pc
import ecoute_ha
import foyer_prive
import installation_alexa
import preuve_alexa
import smart_home
from connexion_pc import ErreurPC
from lambda_function import Refus
from test_bureau import IP, PROFIL, SKILL, AUTRE
from test_console_pc import TUNNEL, reponse, resultat
from test_pieces_pc import ACTIF, NATIF, PC
from test_raccourcis_pc import alias
from test_scripts_ha import HomeAssistant


class Pont(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Réseau interdit")))
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("Processus interdit")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        (self.dossier / "lecteur.dpapi").touch()
        self.profil = dict(deepcopy(PROFIL), natif=NATIF, compte="a"*64)
        for module in (alexa_pc, bureau, console_pc, ecoute_ha, foyer_prive, preuve_alexa, smart_home):
            self.enterContext(patch.object(module, "dossier_pc", return_value=self.dossier))
        for module in (bureau, foyer_prive, smart_home, alexa_pc):
            self.enterContext(patch.object(module, "charger_profil", side_effect=lambda: self.profil.copy()))
        if os.name != "nt":
            for module in (preuve_alexa, foyer_prive):
                self.enterContext(patch.object(module, "_dpapi", side_effect=lambda data, _:data[::-1]))
        self.enterContext(patch.object(bureau, "verrou", side_effect=lambda **_:nullcontext(True)))
        self.enterContext(patch.object(bureau, "enregistrer_profil", side_effect=self.sauver))
        self.maj = self.enterContext(patch.object(console_pc, "enregistrer_profil"))
        self.appel_cli = console_pc.ask
        self.ask = self.enterContext(patch.object(console_pc, "ask"))
        self.ma = self.enterContext(patch.object(smart_home, "MusicAssistant")).return_value
        self.ma.verifier_serveur.return_value = PROFIL["serveur"]
        self.enterContext(patch("pieces_pc.verifier_sortie"))
        self.enterContext(patch("commandes_pc.priorite_utilisateur"))
        self.enterContext(patch.object(smart_home, "priorite_utilisateur"))
        self.ha = HomeAssistant()
        self.http = self.enterContext(patch.object(smart_home, "HTTPConnection"))
        self.http.return_value.getresponse.side_effect = self.reponse_http
        self.acces = dict(adresse=IP, port=80, jeton="acces-ha-fictif")

    def sauver(self, nouveau):
        self.profil = nouveau.copy()

    def reponse_http(self):
        methode, url, contenu, entetes = self.http.return_value.request.call_args.args
        self.assertEqual(entetes["Authorization"], "Bearer " + self.acces["jeton"])
        if url == "/api/config":
            objet = {"components":["script"]}
        else:
            objet = self.ha(methode, url, json.loads(contenu) if contenu else None)
        r = Mock(status=404 if objet is None else 200)
        r.read.return_value = json.dumps(objet).encode()
        return r

    def action(self, nom, **args):
        r = bureau.repondre(json.dumps(dict(action=nom, **args)).encode())
        texte = json.dumps(r)
        for secret in (self.acces["jeton"], self.profil["jeton"], self.profil["serveur"],
                       "studio_maison_", self.profil["compte"]):
            self.assertNotIn(secret, texte)
        return r

    def test_creation_sous_preuve_puis_installation_et_retrait_de_la_route(self):
        initial = reponse()
        del initial["body"]["manifest"]["apis"]["custom"]["endpoint"]
        self.ask.return_value = deepcopy(initial)
        p = dict(skill=SKILL)
        with self.assertRaises(ErreurPC):
            console_pc.associer(p)
        preuve_alexa.enregistrer_creation(SKILL,"organisation-fictive")
        self.assertTrue(preuve_alexa.creation_locale(SKILL,"organisation-fictive"))
        self.assertFalse(preuve_alexa.creation_locale(SKILL,"autre"))
        self.assertFalse(preuve_alexa.creation_locale(AUTRE))
        console_pc.associer(p)
        self.assertIsNone(p["origine"])
        self.assertNotIn("compte", p)
        p["temporaire"] = TUNNEL
        self.ask.side_effect = [deepcopy(initial), {}, reponse(TUNNEL)]
        console_pc.changer_service(p, TUNNEL)
        simulation = resultat(skill=SKILL)
        req = simulation["result"]["skillExecutionInfo"]["invocations"][0]["invocationRequest"]
        req.update(endpoint=TUNNEL["uri"])
        req["body"]["request"] = {"type":"LaunchRequest"}
        self.ask.side_effect = [reponse(TUNNEL), {}, {"statusCode":204},
                                {"id":"test"}, simulation, reponse(TUNNEL)]
        console_pc.associer_apres_liaison(p)
        self.assertRegex(p["compte"], r"^[a-f0-9]{64}$")
        self.ask.side_effect = [reponse(TUNNEL), {}, deepcopy(initial)]
        console_pc.restaurer(p)
        self.assertNotIn("temporaire", p)
        self.assertFalse((self.dossier/"manifeste-session.json").exists())

    def test_une_destination_modifiee_refuse_la_premiere_liaison(self):
        preuve_alexa.enregistrer_creation(SKILL, "organisation-fictive")
        p = dict(skill=SKILL, origine=None, temporaire=TUNNEL)
        self.ask.return_value = reponse()
        with self.assertRaises(ErreurPC):
            console_pc.associer_apres_liaison(p)
        self.assertNotIn("compte", p)
        self.maj.assert_not_called()

    def test_demande_amazon_sans_identifiant_et_erreur_expurgee(self):
        cli = self.dossier / "ask.js"
        cli.touch()
        with patch.object(console_pc, "node_pc", return_value="node-fictif"), \
                patch.object(console_pc, "script_ask", return_value=cli), \
                patch.object(subprocess, "run") as run:
            run.return_value.stdout = b'{}'
            for nom in ("get-vendor-list", "create-skill-for-vendor", "list-skills-for-vendor"):
                self.appel_cli(None, nom)
                self.assertNotIn("--skill-id", run.call_args.args[0])
                self.assertNotIn("--stage", run.call_args.args[0])
            run.side_effect = subprocess.CalledProcessError(
                1, [], stderr=b'{"statusCode":400,"message":"Missing endpoint secret-fictif"}')
            with self.assertRaises(ErreurPC) as erreur:
                self.appel_cli(SKILL, "set-skill-enablement")
            self.assertNotIn("secret-fictif", str(erreur.exception))
            self.assertEqual(erreur.exception.status_code, 400)
            self.assertTrue(erreur.exception.endpoint_manquant)

    def test_retrait_et_reparation_sans_perdre_la_configuration_musicale(self):
        with patch.object(installation_alexa, "executer") as gestion:
            gestion.return_value = dict(ok=True, active=False, skill=SKILL, message="")
            with patch.object(bureau, "verrou", return_value=nullcontext(False)):
                self.assertFalse(self.action("retirer_alexa")["ok"])
                gestion.assert_not_called()
            self.assertTrue(self.action("retirer_alexa")["ok"])
            self.assertTrue(self.profil["alexa_desactivee"])
            self.assertEqual(self.profil["natif"], NATIF)
            with self.assertRaises(ErreurPC):
                alexa_pc.session(self.profil, None, None)
            gestion.return_value = dict(ok=True, active=True, skill=SKILL, message="")
            self.assertTrue(self.action("reparer_alexa")["ok"])
            self.assertNotIn("alexa_desactivee", self.profil)
            self.assertEqual(self.profil["qobuz"], PROFIL["qobuz"])

    def test_horloge_decalee_sans_elargir_la_fenetre_des_commandes(self):
        now = 1700000000.5
        code = "c"*64
        with patch.object(ecoute_ha.time, "time", return_value=now), \
                patch.object(ecoute_ha, "HTTPConnection") as http:
            serveur = http.return_value.getresponse.return_value
            serveur.status = 200
            serveur.getheader.return_value = formatdate(now+49, usegmt=True)
            delta = ecoute_ha._decalage(self.acces)
            self.assertEqual(delta, 49000)
            message = dict(id="contexte-fictif-1", date=round(1000*now)+delta, code=code)
            self.assertTrue(ecoute_ha._accepter(message, [code], {}, delta))
            self.assertFalse(ecoute_ha._accepter(message, [code], {}))
            message["date"] -= 15000
            self.assertFalse(ecoute_ha._accepter(message, [code], {}, delta))
            serveur.getheader.return_value = formatdate(now+3600, usegmt=True)
            with self.assertRaises(ErreurPC):
                ecoute_ha._decalage(self.acces)

    def test_scripts_activation_execution_sans_doublon_et_retrait(self):
        self.assertTrue(self.action("smart_connecter", **self.acces)["ok"])
        fichier = foyer_prive.fichier(self.profil,"smart-home")
        self.assertNotIn(self.acces["jeton"].encode(), fichier.read_bytes())
        r = self.action("smart_apercu")
        ligne = next(s for s in r["scripts"] if s["action"]=="Pause")
        self.assertEqual(ligne["etat"], "creer")
        choix = [ligne["cle"]]
        self.assertFalse(self.action("smart_synchroniser", selection=choix)["ok"])
        self.assertFalse(self.ha.ecritures)
        cree = self.action("smart_synchroniser", selection=choix, version=r["version"])
        self.assertTrue(cree["ok"])
        self.assertFalse(self.action("smart_synchroniser", selection=choix, version=r["version"])["ok"])
        self.assertEqual(len(self.ha.ecritures), 1)
        code, = smart_home.configuration_ecoute(self.profil)["codes"]
        self.assertNotIn(code, json.dumps(cree))
        self.ma.side_effect = [ACTIF,None]
        self.assertTrue(smart_home.executer_script(self.profil, code))
        self.assertEqual(self.ma.call_args, call("player_queues/pause", queue_id=PC))
        self.ma.reset_mock()
        nom = next(iter(self.ha.scripts))
        avant = deepcopy(self.ha.scripts[nom])
        self.ha.scripts[nom]["alias"]="Autre usage"
        with self.assertRaises(Refus):
            smart_home.executer_script(self.profil, code)
        self.ma.assert_not_called()
        self.ha.scripts[nom]=avant
        retour = self.action("smart_retirer", selection=choix, version=cree["version"])
        self.assertTrue(retour["ok"])
        self.assertEqual(retour["smart_home"]["nb_scripts"],0)
        self.assertTrue(self.action("smart_oublier")["ok"])
        self.assertFalse(fichier.exists())
        self.assertFalse(smart_home.executer_script(self.profil, code))

    def test_jeton_limite_au_serveur_associe_et_aux_routes_prevues(self):
        for param in (dict(adresse="192.168.10.11"),dict(port=8095),dict(jeton="x\ny")):
            self.assertFalse(self.action("smart_connecter", **dict(self.acces,**param))["ok"])
        self.ma.verifier_serveur.return_value="autre"
        self.assertFalse(self.action("smart_connecter", **self.acces)["ok"])
        self.http.assert_not_called()
        self.ma.verifier_serveur.return_value=PROFIL["serveur"]
        for statut in (307, 401, 403, 404, 500, 200):
            mock = Mock(status=statut)
            mock.read.return_value=b'null'
            self.http.return_value.getresponse.side_effect=[mock]
            self.assertFalse(self.action("smart_connecter", **self.acces)["ok"])
            self.assertFalse(foyer_prive.fichier(self.profil,"smart-home").exists())
        client=smart_home._client(self.profil,80,self.acces["jeton"])
        self.http.reset_mock()
        with self.assertRaises(Refus):
            client("POST", "/api/services/script/turn_on", {})
        self.http.assert_not_called()

    def test_declaration_de_routine_locale_et_refus_des_doublons(self):
        self.profil.update(zones_alexa=["Salon"], modele_alexa={"version":"1.4","skill":SKILL,
                           "serveur":PROFIL["serveur"]}, raccourcis=[alias(),alias("musique calme","Pause",valeur="")])
        self.profil["raccourcis_alexa"]=deepcopy(self.profil["raccourcis"])
        self.assertFalse(self.action("routine", phrase="inconnu", declencheur="essai")["ok"])
        r=self.action("routine", phrase="ambiance jazz", declencheur="Pause café")
        self.assertTrue(r["ok"])
        self.assertEqual(r["raccourcis"][0]["declencheur"],"pause café")
        self.assertFalse(self.action("routine", phrase="musique calme", declencheur="pause-cafe")["ok"])
        self.assertTrue(self.action("routine", phrase="ambiance jazz", declencheur="")["ok"])
        self.assertTrue(self.action("routine", phrase="musique calme", declencheur="pause-cafe")["ok"])
        self.ask.assert_not_called()
        self.http.assert_not_called()
