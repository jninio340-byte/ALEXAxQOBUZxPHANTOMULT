"""Scripts, comptes et serveur HA simulés. Aucun accès au foyer."""
from copy import deepcopy
import json
import unittest
from unittest.mock import Mock, patch

from connexion_pc import ErreurPC
from lambda_function import Refus
from scripts_ha import commandes, synchroniser, verifier_commande
from test_pieces_pc import AVEC_PC, QOBUZ
from test_raccourcis_pc import alias
from test_testeur_vocal import foyer


EVENEMENT = "studio_maison_" + "b" * 32
PREFIXE = "/api/config/script/config/"


class HomeAssistant:
    def __init__(self):
        self.etats = {}
        self.scripts = {}
        self.ecritures = []
        self.apres = lambda: None
        self.avant = lambda: None

    def __call__(self, methode, chemin, corps=None):
        if chemin == "/api/states" and methode == "GET":
            return deepcopy(list(self.etats.values()))
        if chemin.startswith("/api/states/") and methode == "GET":
            return deepcopy(self.etats.get(chemin.removeprefix("/api/states/")))
        if not chemin.startswith(PREFIXE + "studio_maison_"):
            raise AssertionError(chemin)
        cle = chemin.removeprefix(PREFIXE)
        identifiant = "script." + cle
        if methode == "GET":
            return deepcopy(self.scripts.get(cle))
        self.avant()
        self.ecritures.append((methode, cle))
        if methode == "POST":
            self.scripts[cle] = deepcopy(corps)
            self.etats[identifiant] = dict(entity_id=identifiant, state="off",
                                           attributes=dict(current=0, friendly_name=corps["alias"]))
        elif methode == "DELETE":
            del self.scripts[cle]
            self.etats.pop(identifiant, None)
        else:
            raise AssertionError(methode)
        self.apres()
        return {"result": "ok"}


class Scripts(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.ha = HomeAssistant()
        self.profil = dict(foyer(["Salon", "Cuisine"]), qobuz=QOBUZ)
        self.profil.update(raccourcis=[alias("pause musique", "Pause", valeur=""),
                                       alias("nom du morceau", "Info", valeur=""), alias()])
        self.config = dict(evenement=EVENEMENT, scripts={}, jeton="secret-ha-fictif", autre=True)
        self.sauvegardes = []

    def sauver(self, nouveau):
        self.sauvegardes.append(deepcopy(nouveau))

    def lancer(self, operation="apercu", selection=None, version=None):
        r = synchroniser(self.ha, self.profil, self.config, operation, self.sauver, selection, version)
        self.assertTrue(r["ok"], r["message"])
        self.assertRegex(r["version"], "^[a-f0-9]{64}$")
        for ligne in r["scripts"]:
            self.assertRegex(ligne["cle"], "^[a-f0-9]{32}$")
            self.assertEqual(set(ligne), {"cle", "nom", "zone", "action", "etat", "detail", "gere"})
        for secret in (self.config["jeton"], self.profil["serveur"], self.profil["skill"],
                       "sortie-0", "matin de test", EVENEMENT, *commandes(self.profil, self.config)):
            self.assertNotIn(secret, json.dumps(r, ensure_ascii=False))
        return r

    def choisir(self, action="Pause", zone="Salon", **filtres):
        lignes = self.lancer()["scripts"]
        return next(r for r in lignes if r["action"] == action and r["zone"] == zone
                    and all(r[k] == v for k, v in filtres.items()))

    def installer(self, action="Pause"):
        cle = self.choisir(action)["cle"]
        self.lancer("synchroniser", [cle])
        return cle, "studio_maison_" + cle

    def test_inventaire_raccourcis_locaux_et_piece_pc_historique(self):
        lignes = self.lancer()["scripts"]
        self.assertEqual(len(lignes), 15)
        self.assertTrue(all(r["etat"] == "creer" and not r["gere"] for r in lignes))
        self.assertEqual(self.choisir()["nom"], "pause musique")
        self.assertEqual(self.choisir(zone="Cuisine")["nom"], "Pause musique Cuisine")
        self.assertEqual(self.choisir("Playlist")["nom"], "ambiance jazz")
        self.assertFalse(any(r["action"] == "Info" for r in lignes))
        self.assertFalse(self.ha.ecritures or self.sauvegardes)
        self.profil = dict(AVEC_PC, skill=self.profil["skill"])
        self.assertEqual(len(self.lancer()["scripts"]), 7)
        self.installer()
        self.assertEqual(next(iter(commandes(self.profil, self.config).values()))["zone"], "Salon")

    def test_creation_verification_repetition_et_retrait_explicite(self):
        apercu = self.lancer()
        cle = self.choisir("Playlist")["cle"]
        nom = "studio_maison_" + cle
        resultat = self.lancer("synchroniser", [cle], apercu["version"])
        self.assertTrue(self.config["autre"])
        self.assertEqual(self.ha.ecritures, [("POST", nom)])
        self.assertTrue(self.choisir("Playlist")["gere"])
        self.assertEqual(self.choisir("Playlist")["etat"], "ok")
        self.assertFalse(commandes(self.profil, self.sauvegardes[0]))
        mapping = commandes(self.profil, self.config)
        code = next(iter(mapping))
        self.assertRegex(code, "^[a-f0-9]{64}$")
        self.assertEqual(mapping, {code: dict(zone="Salon", action="Playlist", valeur="matin de test")})
        script = self.ha.scripts[nom]
        self.assertEqual(script["sequence"], [dict(event=EVENEMENT, event_data=dict(code=code))])
        self.assertNotIn("matin de test", json.dumps(script))
        self.lancer("synchroniser", [cle], resultat["version"])
        self.assertEqual(len(self.ha.ecritures), 1)
        self.lancer("retirer", [cle])
        self.assertEqual(self.ha.ecritures[-1], ("DELETE", nom))
        self.assertFalse(self.ha.scripts or self.config["scripts"] or commandes(self.profil, self.config))
        self.assertFalse(self.choisir("Playlist")["gere"])

    def test_renommage_et_retrait_invalident_le_code_precedent(self):
        cle, nom = self.installer("Suivant")
        ancien = next(iter(commandes(self.profil, self.config)))
        self.profil["pieces"]["Séjour"] = self.profil["pieces"].pop("Salon")
        self.assertFalse(commandes(self.profil, self.config))
        avant = self.choisir("Suivant", "Séjour")
        self.assertEqual((avant["cle"], avant["etat"]), (cle, "modifier"))
        self.lancer("synchroniser", [cle])
        self.assertEqual(self.ha.scripts[nom]["alias"], "Musique suivante Séjour")
        self.assertNotIn(ancien, commandes(self.profil, self.config))
        self.profil["pieces"]["Séjour"]["lecteur"] = "autre-lecteur"
        self.assertFalse(commandes(self.profil, self.config))
        self.assertEqual(self.choisir("Suivant", "Séjour", gere=True)["etat"], "retirer")
        self.lancer("retirer", [cle])
        self.assertFalse(self.ha.scripts)

    def test_reparation_si_script_absent_sans_adopter_un_homonyme(self):
        cle, nom = self.installer()
        ancien = self.ha.scripts.pop(nom)
        self.ha.etats.clear()
        ligne = self.choisir()
        self.assertEqual((ligne["etat"], ligne["gere"]), ("creer", True))
        self.lancer("synchroniser", [cle])
        self.assertNotEqual(self.ha.scripts[nom]["sequence"], ancien["sequence"])
        self.ha.scripts[nom]["description"] += " modifié"
        original = deepcopy(self.ha.scripts)
        self.assertEqual(self.choisir()["etat"], "conflit")
        for action in ("synchroniser", "retirer"):
            with self.assertRaises(Refus):
                self.lancer(action, [cle])
        self.assertEqual(self.ha.scripts, original)

    def test_doublon_entite_externe_et_mise_en_memoire_interdite(self):
        cle = self.choisir()["cle"]
        self.ha.etats["scene.exemple"] = dict(entity_id="scene.exemple", state="off",
                                             attributes=dict(friendly_name="Pausé-musique"))
        self.assertEqual(self.choisir()["etat"], "conflit")
        with self.assertRaises(Refus):
            self.lancer("synchroniser", [self.choisir("Suivant")["cle"], cle])
        self.ha.etats.clear()
        self.ha.scripts["studio_maison_" + cle] = {"alias": "Script local"}
        with self.assertRaises(Refus):
            self.lancer("synchroniser", [cle])
        self.assertFalse(self.ha.ecritures or self.sauvegardes)

    def test_pas_de_modification_d_un_script_en_cours(self):
        cle, nom = self.installer()
        for etat, nombre in (("on", 0), ("off", 1), ("unavailable", 0)):
            item = self.ha.etats["script." + nom]
            item["state"] = etat
            item["attributes"]["current"] = nombre
            self.assertEqual(self.choisir()["etat"], "conflit")
            with self.assertRaises(Refus):
                self.lancer("retirer", [cle])
        self.assertEqual(len(self.ha.ecritures), 1)

    def test_apercu_perime_selection_manquante_ou_etrangere(self):
        cle = self.choisir()["cle"]
        version = self.lancer()["version"]
        self.profil["raccourcis"][0]["phrase"] = "pause café"
        with self.assertRaises(Refus):
            self.lancer("synchroniser", [cle], version)
        for selection in (None, [], [cle, cle], ["autre"], ["../exemple"], [None], cle):
            with self.assertRaises(Refus):
                self.lancer("synchroniser", selection)
        with self.assertRaises(Refus):
            self.lancer("retirer", [cle])
        self.assertFalse(self.ha.ecritures or self.sauvegardes)

    def test_reprise_apres_coupure_entre_reponse_et_sauvegarde(self):
        cle = self.choisir()["cle"]
        self.ha.apres = Mock(side_effect=ErreurPC("Réponse perdue"))
        with self.assertRaises(ErreurPC):
            self.lancer("synchroniser", [cle])
        self.ha.apres = lambda: None
        self.config = self.sauvegardes[-1]
        self.assertFalse(commandes(self.profil, self.config))
        self.assertEqual(self.choisir()["etat"], "modifier")
        self.lancer("synchroniser", [cle])
        self.assertEqual(len(self.ha.ecritures), 1)
        self.assertTrue(commandes(self.profil, self.config))
        self.ha.apres = Mock(side_effect=ErreurPC("Réponse perdue"))
        with self.assertRaises(ErreurPC):
            self.lancer("retirer", [cle])
        self.ha.apres = lambda: None
        self.config = self.sauvegardes[-1]
        self.assertFalse(commandes(self.profil, self.config))
        self.lancer("retirer", [cle])
        self.assertEqual(len(self.ha.ecritures), 2)
        self.assertFalse(self.config["scripts"])

    def test_sauvegarde_preliminaire_obligatoire_et_lecture_finale(self):
        cle = self.choisir()["cle"]
        with self.assertRaises(OSError):
            synchroniser(self.ha, self.profil, self.config, "synchroniser",
                         Mock(side_effect=OSError("Écriture refusée")), [cle])
        self.assertFalse(self.ha.ecritures or self.config["scripts"])
        self.ha.apres = lambda: self.ha.scripts.clear()
        with self.assertRaises(ErreurPC):
            self.lancer("synchroniser", [cle])
        self.assertFalse(commandes(self.profil, self.config))

    def test_diffusion_ne_reutilise_ni_plafond_reduit_ni_sortie_retiree(self):
        volume = alias("volume tranquille", "Volume", valeur="4")
        self.profil["raccourcis"].append(volume)
        self.installer("Volume")
        self.assertEqual(next(iter(commandes(self.profil, self.config).values()))["valeur"], "4")
        self.profil["pieces"]["Salon"]["plafond"] = 3
        with self.assertRaises(Refus):
            commandes(self.profil, self.config)
        self.profil["raccourcis"].remove(volume)
        self.assertFalse(commandes(self.profil, self.config))
        self.profil["pieces"] = {}
        self.assertFalse(commandes(self.profil, self.config))

    def test_commande_testee_a_la_reception_et_aucune_donnee_etrangere(self):
        cle, nom = self.installer()
        code = next(iter(commandes(self.profil, self.config)))
        self.ha.etats["script." + nom]["state"] = "on"  # vient de produire son événement
        self.assertEqual(verifier_commande(self.ha, self.profil, self.config, code),
                         dict(zone="Salon", action="Pause", valeur=""))
        for inconnu in (None, {}, "0" * 64, cle):
            with self.assertRaises(Refus):
                verifier_commande(self.ha, self.profil, self.config, inconnu)
        self.ha.scripts[nom]["sequence"][0]["event_data"]["player_id"] = "autre"
        with self.assertRaises(Refus):
            verifier_commande(self.ha, self.profil, self.config, code)
        del self.ha.scripts[nom]
        with self.assertRaises(Refus):
            verifier_commande(self.ha, self.profil, self.config, code)

    def test_refus_foyer_evenement_ou_skill_modifies(self):
        cle, _ = self.installer()
        for champ in ("serveur", "skill", "qobuz", "evenement"):
            objet = self.config if champ == "evenement" else self.profil
            with patch.dict(objet, {champ: "studio_maison_" + "f" * 32}):
                with self.assertRaises(Refus):
                    self.lancer("retirer", [cle])
                with self.assertRaises(Refus):
                    commandes(self.profil, self.config)
        self.assertEqual(len(self.ha.ecritures), 1)

    def test_changement_exterieur_entre_le_controle_et_le_retrait(self):
        cle, nom = self.installer()
        def modifier(nouveau):
            self.sauver(nouveau)
            self.ha.scripts[nom]["icon"] = "mdi:home"
        with self.assertRaises(Refus):
            synchroniser(self.ha, self.profil, self.config, "retirer", modifier, [cle])
        self.assertTrue(self.ha.scripts[nom].get("icon"))
        self.assertFalse(commandes(self.profil, self.config))
        self.assertEqual(self.choisir()["etat"], "conflit")
        self.assertEqual(len(self.ha.ecritures), 1)

    def test_action_commencee_en_cours_de_synchronisation(self):
        cle, nom = self.installer()
        def demarrer(nouveau):
            self.sauver(nouveau)
            self.ha.etats["script." + nom]["state"] = "on"
        self.profil["raccourcis"][0]["phrase"] = "pause café"
        with self.assertRaises(Refus):
            synchroniser(self.ha, self.profil, self.config, "synchroniser", demarrer, [cle])
        self.assertEqual(self.ha.scripts[nom]["alias"], "pause musique")
        self.assertEqual(len(self.ha.ecritures), 1)

    def test_meme_cible_deux_formules_et_doublon_de_scene(self):
        self.profil["raccourcis"].append(alias("moment calme", "Pause", valeur=""))
        self.assertEqual(len(self.lancer()["scripts"]), 15)
        self.assertEqual(self.choisir()["nom"], "pause musique")
        self.profil["raccourcis"].append(alias("musique suivante cuisine", "Playlist", valeur="autre playlist"))
        self.assertEqual(self.choisir("Suivant", "Cuisine")["etat"], "conflit")
        self.assertEqual(self.choisir("Playlist", "Salon")["nom"], "ambiance jazz")
