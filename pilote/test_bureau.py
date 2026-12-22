"""Contrat de l’application Windows. Aucune commande réelle, aucune identité locale."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call, patch

import bureau
from connexion_pc import ErreurPC
from test_controle_pc import ETAT, PC, QOBUZ, LIRE, morceau


SKILL = "amzn1.ask.skill.11111111-2222-3333-4444-555555555555"
AUTRE = "amzn1.ask.skill.22222222-2222-3333-4444-555555555555"
IP = "192.168.10.8"
SORTIE = "portaudio:directsound:Haut-parleurs (fictifs)"
PROFIL = {"adresse": IP, "skill": SKILL, "jeton": "jeton-prive", "serveur": "instance-privee",
          "lecteur": PC, "qobuz": QOBUZ, "compte": "empreinte-privee", "origine": {"uri": "origine-privee"}}
SOURCE = {"domain": "qobuz", "instance_id": QOBUZ, "available": True}


def piste(numero):
    resultat = morceau()
    resultat.update(item_id=str(numero), uri=f"{QOBUZ}://track/{numero}", name=f"Nuage {numero}",
                    artists=[{"name": "Artiste fictif"}], album={"name": "Album fictif"}, duration=123)
    resultat["provider_mappings"][0]["item_id"] = str(numero)
    return resultat


class TestBureau(unittest.TestCase):
    def setUp(self):
        self.racine = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.enterContext(patch.object(bureau, "dossier_pc", return_value=self.racine))
        self.profil = self.enterContext(patch.object(bureau, "charger_profil", return_value=PROFIL.copy()))
        self.sauver = self.enterContext(patch.object(bureau, "enregistrer_profil"))
        self.verifier = self.enterContext(patch.object(bureau, "verifier_sortie"))
        self.actif = self.enterContext(patch.object(bureau, "relais_actif", return_value=False))
        self.api = self.enterContext(patch.object(bureau, "MusicAssistant"))
        self.service = self.api.return_value
        self.ask = self.enterContext(patch.object(bureau, "manifeste"))
        self.processus = self.enterContext(patch.object(subprocess, "Popen"))
        self.lancer = self.enterContext(patch.object(subprocess, "run"))
        self.lancer.return_value.returncode = 0
        self.programme = self.enterContext(patch.object(bureau, "_programme", return_value=self.racine / "lecteur.exe"))
        self.lister = self.enterContext(patch.object(subprocess, "check_output"))
        self.lister.return_value = b""

    def envoyer(self, action, **params):
        resultat = bureau.repondre(json.dumps({"action": action, **params}).encode())
        self.assertIs(type(resultat["ok"]), bool)
        self.assertIsInstance(resultat["message"], str)
        for interdit in ("jeton-prive", "instance-privee", "empreinte-privee", "origine-privee",
                         "lecteur-prive", "url-privee", "client-prive", "retour-prive", QOBUZ):
            self.assertNotIn(interdit, json.dumps(resultat, ensure_ascii=False))
        return resultat

    def test_premiere_ouverture_et_sonde_sans_profil(self):
        with patch.object(bureau, "_adresse_vm", return_value=""):
            initial = self.envoyer("etat")
        self.assertTrue(initial["ok"])
        self.assertFalse(any(initial[k] for k in ("profil", "serveur", "acces", "connecte", "lecteur")))
        self.assertEqual((initial["lecture"], initial["volume"], initial["adresse"]), ("idle", -1, ""))
        for incorrecte in ("https://example.org", "127.0.0.1", "192.168.0.0/16", "10.1.1.1:8095", 123):
            self.assertFalse(self.envoyer("etat", adresse=incorrecte)["serveur"])
        self.api.assert_not_called()
        self.assertTrue(self.envoyer("etat", adresse=IP)["serveur"])
        self.api.assert_called_once_with(IP)
        self.service.verifier_serveur.assert_called_once_with()
        self.profil.assert_not_called()
        self.service.assert_not_called()

    def test_etat_natif_distingue_profil_relais_et_lecteur(self):
        (self.racine / "lecteur.dpapi").touch()
        self.actif.return_value = True
        (self.racine / "automatique.json").write_text(json.dumps({"etat": "connecté"}))
        natif = {"client": "client-prive", "lecteur": "lecteur-prive", "sortie": SORTIE}
        self.profil.return_value.update(natif=natif, temporaire={"uri": "url-privee"})
        lecteur = dict(ETAT, player_id=natif["lecteur"], playback_state="playing",
                        active_source=natif["lecteur"], device_info={"model": "sendspin-cli",
                        "manufacturer": "sendspin-cpp-cli", "identifiers": {"uuid": natif["client"]}})
        file = {"queue_id": natif["lecteur"], "current_item": {"media_item": piste(1)},
                "elapsed_time": 23.5}
        self.service.side_effect = [[SOURCE], lecteur, file]
        r = self.envoyer("etat", adresse="10.0.0.2")
        self.assertTrue(all(r[k] for k in ("ok", "profil", "relais", "serveur", "connecte", "acces",
                                          "qobuz", "lecteur", "natif")))
        self.assertEqual((r["skill"], r["adresse"], r["sortie"]), (SKILL, IP, SORTIE))
        self.assertEqual((r["titre"], r["artiste"], r["album"]), ("Nuage 1", "Artiste fictif", "Album fictif"))
        self.assertEqual((r["duree"], r["position"], r["lecture"], r["volume"]), (123, 23.5, "playing", 4))
        self.verifier.assert_called_once_with(natif)
        self.service.verifier_serveur.assert_called_once_with(PROFIL["serveur"])
        self.api.assert_called_once_with(IP, PROFIL["jeton"], delai=4)
        self.service.side_effect = [[SOURCE], dict(lecteur, device_info={"identifiers": {"uuid": "autre"}})]
        r = self.envoyer("etat")
        self.assertFalse(r["lecteur"] or r["connecte"])
        self.assertTrue(r["relais"])
        self.verifier.side_effect = ErreurPC("Lecteur temporairement absent.")
        self.service.side_effect = [[SOURCE]]
        r = self.envoyer("etat")
        self.assertFalse(r["lecteur"])
        self.assertEqual(r["lecture"], "idle")
        self.service.verifier_serveur.side_effect = ErreurPC("Serveur incorrect.")
        self.service.reset_mock()
        self.assertFalse(self.envoyer("etat")["serveur"])
        self.service.assert_not_called()

    def test_selection_recherche_qobuz_et_nouvelle_verification(self):
        contenu = {"tracks": [piste(i) for i in range(10)]}
        self.service.return_value = contenu
        requete = dict(intention="TitreSalon", valeur="Nom de chanson")
        reponse = self.envoyer("rechercher", **requete)
        self.assertEqual(len(reponse["resultats"]), 8)
        self.service.assert_called_once_with("music/search", search_query=requete["valeur"],
                                             media_types=["track"], providers=[QOBUZ], limit=8)
        choix = reponse["resultats"][6]
        self.assertEqual(set(choix), {"titre", "artiste", "duree", "album", "cle"})
        self.assertEqual(choix["titre"], "Nuage 6")
        self.assertRegex(choix["cle"], "^[a-f0-9]{64}$")
        self.service.reset_mock()
        self.service.side_effect = [ETAT, {"tracks": [piste(6), piste(2)]}, ETAT, None]
        self.assertTrue(self.envoyer("choisir", cle=choix["cle"], **requete)["ok"])
        self.assertEqual(self.service.call_args_list, [
            LIRE, call("music/search", search_query=requete["valeur"], media_types=["track"],
                       providers=[QOBUZ], limit=8), LIRE,
            call("player_queues/play_media", media=piste(6)["uri"], queue_id=PC, option="replace")])
        for reponses in ([ETAT, {"tracks": [piste(2)]}], [ETAT, contenu, dict(ETAT, volume_level=7)]):
            self.service.reset_mock()
            self.service.side_effect = reponses
            self.assertFalse(self.envoyer("choisir", cle=choix["cle"], **requete)["ok"])
            self.assertEqual(self.service.call_count, len(reponses))
        self.api.reset_mock()
        for params in ({}, {"cle": None}, {"cle": "https://example.org"}, {"cle": "123"}):
            self.assertFalse(self.envoyer("choisir", **requete, **params)["ok"])
        self.api.assert_not_called()

    def test_commandes_limitees_au_lecteur_verifie(self):
        for action in ("rechercher", "choisir", "commande"):
            for nom in ("PauseCuisine", "TransfererSalon", "TransfererCuisine", "Inconnu"):
                self.assertFalse(self.envoyer(action, intention=nom)["ok"])
        self.api.assert_not_called()
        self.assertFalse(self.envoyer("commande", intention="VolumeSalon", valeur=90)["ok"])
        self.service.assert_not_called()
        self.service.side_effect = [ETAT, None]
        self.assertTrue(self.envoyer("commande", intention="VolumeSalon", valeur=4,
                                    lecteur="intrus", plafond=100)["ok"])
        self.assertEqual(self.service.call_args_list, [LIRE, call("players/cmd/volume_set",
                                                                 player_id=PC, volume_level=4)])
        self.profil.return_value["natif"] = {"lecteur": "lecteur-prive", "client": "client-prive"}
        self.verifier.side_effect = ErreurPC("Lecteur refusé.")
        self.service.reset_mock()
        self.assertFalse(self.envoyer("commande", intention="PauseSalon")["ok"])
        self.service.assert_not_called()

    def test_sorties_directsound_uniquement_et_association(self):
        self.lister.return_value = """Output devices (-o):
   1  Autre sortie   mme  2 ch  44100 Hz
  25  Haut-parleurs (fictifs)      directsound   8 ch   44100 Hz
  31  Haut-parleurs (fictifs)      directsound   8 ch   44100 Hz
Input devices (--input):
  11  Microphone fictif            directsound   2 ch   44100 Hz
""".encode()
        self.assertEqual(self.envoyer("sorties")["sorties"], [SORTIE])
        self.assertFalse(self.envoyer("associer", sortie="portaudio:directsound:Microphone fictif")["ok"])
        self.lancer.assert_not_called()
        self.assertTrue(self.envoyer("associer", sortie=SORTIE)["ok"])
        self.assertEqual(self.lancer.call_args.args[0][-3:], ["--associer-lecteur", "--sortie", SORTIE])
        self.assertEqual(self.lancer.call_args.kwargs["stderr"], subprocess.DEVNULL)

    def test_interdire_modification_et_demarrage_durant_session(self):
        self.actif.return_value = True
        for action in ("associer", "connecter", "modifier", "demarrer"):
            self.assertFalse(self.envoyer(action, skill=AUTRE, adresse=IP, sortie=SORTIE)["ok"])
        self.lancer.assert_not_called()
        self.ask.assert_not_called()
        self.sauver.assert_not_called()
        self.processus.assert_not_called()
        self.assertTrue(self.envoyer("arreter")["ok"])
        self.assertEqual(self.lancer.call_args.args[0][-1], "--arreter")

    def test_modifier_conserve_seulement_les_acces_du_foyer(self):
        with patch.object(bureau, "verrou", side_effect=lambda **_: nullcontext(True)):
            self.profil.return_value["natif"] = {"lecteur": "lecteur-prive"}
            self.profil.return_value["temporaire"] = {"uri": "url-privee"}
            self.assertFalse(self.envoyer("modifier", skill=AUTRE)["ok"])
            self.profil.return_value.pop("temporaire")
            self.ask.return_value = ({"apis": {"custom": {"endpoint": {"uri": "url-privee"}}}}, "etag")
            self.assertFalse(self.envoyer("modifier", skill=AUTRE)["ok"])
            self.sauver.assert_not_called()
            self.ask.return_value[0]["apis"]["custom"]["endpoint"]["uri"] = "arn:aws:lambda:test:function:ReflectorTemplateSkill"
            self.ask.return_value[0]["publishingInformation"] = {"locales": {"fr-FR": {"name": "Studio Maison"}}}
            self.assertFalse(self.envoyer("modifier", skill=AUTRE)["ok"])
            self.ask.return_value[0]["apis"]["custom"]["endpoint"]["uri"] = "arn:aws:lambda:eu-west-1:000000000000:function:ReflectorTemplateSkill"
            self.assertTrue(self.envoyer("modifier", skill=AUTRE)["ok"])
            profil = self.sauver.call_args.args[0]
            self.assertFalse("compte" in profil or "origine" in profil)
            self.assertEqual((profil["skill"], profil["jeton"], profil["natif"]["lecteur"]),
                             (AUTRE, PROFIL["jeton"], "lecteur-prive"))

    def test_lancement_confirme_par_verrou_et_parametres_controles(self):
        self.actif.side_effect = [False, True]
        self.profil.return_value["natif"] = {"lecteur": "lecteur-prive"}
        self.processus.return_value.poll.return_value = None
        self.assertTrue(self.envoyer("demarrer")["ok"])
        self.assertEqual(self.processus.call_args.args[0][-1], "--automatique")
        self.assertEqual(self.processus.call_args.kwargs["stdout"], subprocess.DEVNULL)
        self.actif.side_effect = None
        self.actif.return_value = False
        self.assertFalse(self.envoyer("connecter", adresse="203.0.113.1", skill=SKILL)["ok"])
        self.lancer.assert_not_called()
        self.assertTrue(self.envoyer("connecter", adresse=IP, skill=SKILL)["ok"])
        self.assertEqual(self.lancer.call_args.args[0][-3:], ["--connecter", IP, SKILL])
        self.lancer.side_effect = subprocess.TimeoutExpired("retour-prive", 1)
        self.assertFalse(self.envoyer("connecter", adresse=IP, skill=SKILL)["ok"])

    def test_json_et_erreurs_sans_donnees_techniques(self):
        for texte in (b"", b"[]", b"{}", b"null", b"[" * 17000, b"\xff", b'{"action":"autre"}'):
            self.assertFalse(bureau.repondre(texte)["ok"])
        self.profil.side_effect = ValueError("retour-prive")
        self.assertFalse(self.envoyer("commande", intention="PauseSalon")["ok"])

    @unittest.skipUnless(os.name == "nt", "Verrou Windows")
    def test_verrou_exclusif_non_bloquant(self):
        with bureau.verrou(modifier=True) as premier:
            self.assertTrue(premier)
            with bureau.verrou() as second:
                self.assertFalse(second)
        with bureau.verrou() as libre:
            self.assertTrue(libre)
