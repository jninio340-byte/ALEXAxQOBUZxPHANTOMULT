"""Associations et préférences sur des profils fictifs et une horloge contrôlée."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import dialogue_pc as dialogue
from connexion_pc import ErreurPC
from lambda_function import Refus
from test_bureau import PROFIL
from test_groupes_pc import profil_groupe, ZONES


ECHO = "a" * 64
AUTRE = "b" * 64
SESSION = "d" * 64
REGLAGES = dict(enchainer=True, mode="attenuation", reprise=True, reduction=60, delai=2, zones=ZONES)


class Dialogue(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Accès réseau")))
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(dialogue, "dossier_pc", return_value=self.dossier))
        (self.dossier / "lecteur.dpapi").touch()
        self.fichier = self.dossier / "dialogue.dpapi"
        if os.name != "nt":
            # Les essais Windows utilisent le vrai chiffrement DPAPI.
            self.enterContext(patch.object(dialogue, "_dpapi", side_effect=lambda data, _: data[::-1]))
        self.temps = self.enterContext(patch.object(dialogue, "time"))
        self.temps.time.return_value = 10_000
        self.profil = profil_groupe(dict(deepcopy(PROFIL), compte="c"*64, acces_ma={"compte": "ma-fictif"}))
        self.profil.update(zones_alexa=ZONES.copy(), modele_alexa=dict(
            serveur=PROFIL["serveur"], skill=PROFIL["skill"], version="1.3", empreinte="modele-fictif"))
        self.actuel = self.enterContext(patch.object(dialogue, "charger_profil", side_effect=lambda: self.profil))

    def demander(self, action, **args):
        retour = dialogue.configurer_dialogue(self.profil, dict(action=action, **args))
        self.assertTrue(retour["ok"])
        for interdit in (ECHO, AUTRE, self.profil["jeton"], self.profil["skill"], self.profil["serveur"]):
            self.assertNotIn(interdit, json.dumps(retour))
        return retour

    def detecter(self, appareil=ECHO):
        self.assertTrue(self.demander("detecter_echo")["attente_echo"])
        self.assertTrue(dialogue.observer_echo(self.profil, appareil))
        cle = dialogue.etat_dialogue(self.profil)["candidat_echo"]
        self.assertRegex(cle, "^[a-f0-9]{32}$")
        return cle

    def associer(self, appareil=ECHO, nom="Dot de démonstration", zone=ZONES[0]):
        return self.demander("associer_echo", cle=self.detecter(appareil), nom=nom, zone=zone)["echos"][-1]

    def test_sans_demande_pas_de_fichier_ni_detection(self):
        self.assertFalse(dialogue.observer_echo(self.profil, ECHO))
        self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO), (dialogue._defaut(), None))
        dialogue.lier_dialogue(self.profil)
        etat = dialogue.etat_dialogue(self.profil)
        self.assertEqual(etat["conversation"]["mode"], "aucun")
        self.assertFalse(etat["conversation"]["enchainer"] or etat["attente_echo"] or etat["echos"])
        self.assertEqual(list(self.dossier.iterdir()), [self.dossier / "lecteur.dpapi"])
        self.demander("conversation", **REGLAGES)
        avant = self.fichier.read_bytes()
        self.assertFalse(dialogue.observer_echo(self.profil, ECHO))
        self.assertEqual(self.fichier.read_bytes(), avant)

    def test_piece_pour_un_seul_tour_et_sans_exposition_au_bureau(self):
        self.assertIsNone(dialogue.prendre_piece(self.profil, SESSION, ECHO))
        self.assertFalse(self.fichier.exists())
        initial = dialogue.etat_dialogue(self.profil)
        for categorie in (None, "Titre", "Artiste", "Album", "Playlist"):
            with self.subTest(categorie=categorie):
                dialogue.retenir_piece(self.profil, SESSION, ECHO, ZONES[0], categorie)
                self.assertEqual(dialogue.etat_dialogue(self.profil), initial)
                self.assertNotIn(SESSION.encode(), self.fichier.read_bytes())
                self.assertEqual(dialogue.prendre_piece(self.profil, SESSION, ECHO), (ZONES[0], categorie))
                self.assertIsNone(dialogue.prendre_piece(self.profil, SESSION, ECHO))

    def test_choix_distincts_par_session_echo_et_simulateur(self):
        autre_session = "e" * 64
        attentes = [(SESSION, ECHO, ZONES[0], "Titre"), (SESSION, AUTRE, ZONES[1], "Album"),
                    (autre_session, ECHO, ZONES[1], "Artiste"), (SESSION, None, ZONES[0], None)]
        for session, appareil, zone, categorie in attentes:
            dialogue.retenir_piece(self.profil, session, appareil, zone, categorie)
        self.assertIsNone(dialogue.prendre_piece(self.profil, autre_session, None))
        self.assertIsNone(dialogue.prendre_piece(self.profil, autre_session, AUTRE))
        for session, appareil, zone, categorie in reversed(attentes):
            self.assertEqual(dialogue.prendre_piece(self.profil, session, appareil), (zone, categorie))

    def test_choix_expire_a_45_secondes_et_si_l_horloge_recule(self):
        for delai, attendu in ((44.9, (ZONES[0], None)), (45, None), (-1, None)):
            with self.subTest(delai=delai):
                self.temps.time.return_value = 10_000
                dialogue.retenir_piece(self.profil, SESSION, None, ZONES[0])
                self.temps.time.return_value += delai
                self.assertEqual(dialogue.prendre_piece(self.profil, SESSION, None), attendu)
                self.temps.time.return_value = 10_001
                self.assertIsNone(dialogue.prendre_piece(self.profil, SESSION, None))

    def test_choix_bornes_remplacement_et_prise_concurrente(self):
        for numero in range(dialogue._MAX_ATTENTES + 1):
            dialogue.retenir_piece(self.profil, f"{numero:064x}", ECHO, ZONES[0])
        self.assertIsNone(dialogue.prendre_piece(self.profil, "0" * 64, ECHO))
        derniere = f"{dialogue._MAX_ATTENTES:064x}"
        dialogue.retenir_piece(self.profil, derniere, ECHO, ZONES[1], "Album")
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultats = list(pool.map(lambda s: dialogue.prendre_piece(self.profil, s, ECHO), [derniere] * 2))
        self.assertCountEqual(resultats, [(ZONES[1], "Album"), None])

    def test_choix_refuse_sans_session_valide_piece_synchronisee_ou_categorie_connue(self):
        for session, appareil in ((None, ECHO), ("d"*63, ECHO), (SESSION, "g"*64), (SESSION, {})):
            with self.subTest(session=session, appareil=appareil):
                with self.assertRaises(Refus):
                    dialogue.retenir_piece(self.profil, session, appareil, ZONES[0])
                with self.assertRaises(Refus):
                    dialogue.prendre_piece(self.profil, session, appareil)
        self.profil["zones_alexa"] = [ZONES[0]]
        for zone, categorie in ((ZONES[1], None), ("*", None), ("Inconnue", "Titre"),
                                (ZONES[0], "Musique"), (ZONES[0], "Pause"), (ZONES[0], [])):
            with self.subTest(zone=zone, categorie=categorie), self.assertRaises(Refus):
                dialogue.retenir_piece(self.profil, SESSION, ECHO, zone, categorie)
        self.assertFalse(self.fichier.exists())

    def test_choix_isole_du_foyer_et_des_comptes(self):
        dialogue.retenir_piece(self.profil, SESSION, ECHO, ZONES[0])
        for cle in ("serveur", "skill", "qobuz", "compte", "acces_ma"):
            initial = self.profil[cle]
            self.profil[cle] = {"compte": "autre"} if cle == "acces_ma" else "autre"
            with self.subTest(cle=cle):
                self.assertIsNone(dialogue.prendre_piece(self.profil, SESSION, ECHO))
            self.profil[cle] = initial
        self.assertEqual(dialogue.prendre_piece(self.profil, SESSION, ECHO), (ZONES[0], None))

    def test_choix_consomme_meme_si_piece_ou_modele_a_change(self):
        initial = deepcopy(self.profil)
        for champ in ("modele", "zones", "lecteur", "suppression"):
            with self.subTest(champ=champ):
                dialogue.retenir_piece(self.profil, SESSION, ECHO, ZONES[0])
                if champ == "modele":
                    self.profil["modele_alexa"]["empreinte"] = "autre-modele"
                elif champ == "zones":
                    self.profil["zones_alexa"] = [ZONES[1]]
                elif champ == "lecteur":
                    self.profil["pieces"][ZONES[0]]["cle"] = "f"*64
                else:
                    del self.profil["pieces"][ZONES[0]]
                with self.assertRaises(Refus):
                    dialogue.prendre_piece(self.profil, SESSION, ECHO)
                self.profil = deepcopy(initial)
                self.assertIsNone(dialogue.prendre_piece(self.profil, SESSION, ECHO))

    def test_preferences_avant_connexion_et_liaison_definitive_aux_comptes(self):
        compte = self.profil.pop("compte")
        ma = self.profil.pop("acces_ma")
        self.assertEqual(self.demander("conversation", **REGLAGES)["conversation"], REGLAGES)
        with self.assertRaises(Refus):
            self.demander("detecter_echo")
        self.profil.update(compte=compte, acces_ma=ma)
        dialogue.lier_dialogue(self.profil)
        self.assertEqual(dialogue.contexte_dialogue(self.profil, None), (REGLAGES, None))
        self.associer()
        avant = self.fichier.read_bytes()
        for cle in ("serveur", "skill", "compte", "qobuz", "acces_ma"):
            valeur = {"compte": "autre"} if cle == "acces_ma" else "autre"
            ancien = self.profil[cle]
            self.profil[cle] = valeur
            dialogue.lier_dialogue(self.profil)
            self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO), (dialogue._defaut(), None))
            self.profil[cle] = ancien
        self.assertEqual(self.fichier.read_bytes(), avant)
        self.profil["jeton"] = "autre-jeton-fictif"
        self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO), (REGLAGES, ZONES[0]))

    def test_limites_strictes_et_echec_sans_ecrasement(self):
        self.demander("conversation", **REGLAGES)
        avant = self.fichier.read_bytes()
        for champs in (dict(enchainer=1), dict(delai=True), dict(delai=11), dict(delai=-1),
                       dict(reduction=19), dict(reduction=101), dict(reduction="20"),
                       dict(mode="volume"), dict(reprise=0), dict(zones="Séjour"),
                       dict(zones=[]), dict(zones=[ZONES[1], ZONES[1]]), dict(zones=["Autre"])):
            with self.subTest(champs=champs), self.assertRaises(Refus):
                self.demander("conversation", **dict(REGLAGES, **champs))
        self.assertEqual(self.fichier.read_bytes(), avant)
        for mode, zones, reduction, delai in (("aucun", [], 20, 0), ("pause", ZONES, 100, 10)):
            options = dict(REGLAGES, mode=mode, zones=zones, reduction=reduction, delai=delai, reprise=False)
            self.assertEqual(self.demander("conversation", **options)["conversation"], options)

    def test_detection_confirmee_une_seule_fois_et_oubli(self):
        self.demander("conversation", **REGLAGES)
        cle = self.detecter()
        self.assertTrue(dialogue.observer_echo(self.profil, ECHO))
        self.assertEqual(dialogue.etat_dialogue(self.profil)["candidat_echo"], cle)
        self.assertIsNone(dialogue.contexte_dialogue(self.profil, ECHO)[1])
        for tentative, nom, zone in ((ECHO, "Echo", ZONES[0]), (cle, "Echo", "Autre"),
                                     (cle, "  ", ZONES[0]), (cle, "e"*49, ZONES[0]),
                                     (cle, "texte\ninvalide", ZONES[0])):
            with self.assertRaises(Refus):
                self.demander("associer_echo", cle=tentative, nom=nom, zone=zone)
        reponse = self.demander("associer_echo", cle=cle, nom="Mon   Echo", zone=ZONES[0])
        premier, = reponse["echos"]
        self.assertEqual(premier["nom"], "Mon Echo")
        self.assertNotEqual(cle, premier["cle"])
        self.assertFalse(reponse["attente_echo"] or reponse["candidat_echo"])
        self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO), (REGLAGES, ZONES[0]))
        with self.assertRaises(Refus):
            self.demander("associer_echo", cle=cle, nom="Autre", zone=ZONES[1])
        with self.assertRaises(Refus):
            self.associer(ECHO, "Autre", ZONES[1])
        with self.assertRaises(Refus):
            self.associer(AUTRE, "mon echo", ZONES[1])
        second = self.associer(AUTRE, "Autre", ZONES[1])
        self.assertEqual(dialogue.contexte_dialogue(self.profil, AUTRE), (REGLAGES, ZONES[1]))
        for texte in (ECHO, AUTRE, "Mon Echo", self.profil["compte"], self.profil["jeton"]):
            self.assertNotIn(texte.encode(), self.fichier.read_bytes())
        with self.assertRaises(Refus):
            self.demander("oublier_echo", cle=ECHO)
        self.assertEqual(self.demander("oublier_echo", cle=premier["cle"])["echos"], [second])
        self.assertIsNone(dialogue.contexte_dialogue(self.profil, ECHO)[1])

    def test_annulation_expiration_et_concurrence(self):
        self.demander("detecter_echo")
        for appareil in ("amzn1.ask.device.exemple", "b"*63, "g"*64, {}, None):
            self.assertFalse(dialogue.observer_echo(self.profil, appareil))
        cle = self.detecter()
        self.temps.time.return_value += 90
        self.assertFalse(dialogue.etat_dialogue(self.profil)["attente_echo"])
        self.assertFalse(dialogue.observer_echo(self.profil, AUTRE))
        with self.assertRaises(Refus):
            self.demander("associer_echo", cle=cle, nom="Echo", zone=ZONES[0])
        self.demander("detecter_echo")
        self.temps.time.return_value -= 5
        self.assertFalse(dialogue.observer_echo(self.profil, ECHO))
        self.demander("detecter_echo")
        self.demander("annuler_echo")
        self.assertFalse(dialogue.observer_echo(self.profil, ECHO))
        self.demander("detecter_echo")
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultats = list(pool.map(lambda a: dialogue.observer_echo(self.profil, a), [ECHO, AUTRE]))
        self.assertEqual(sum(resultats), 1)
        etat = dialogue.etat_dialogue(self.profil)
        self.assertFalse(etat["attente_echo"] or etat["candidat_echo"] or etat["echos"])

    def test_piece_retiree_ou_remplacee_bloque_tout_repli(self):
        self.demander("conversation", **REGLAGES)
        echo = self.associer()
        self.profil["pieces"][ZONES[0]]["cle"] = "f"*64
        reglages, zone = dialogue.contexte_dialogue(self.profil, ECHO)
        self.assertEqual(zone, "")
        self.assertEqual(reglages["zones"], [ZONES[1]])
        self.assertFalse(dialogue.etat_dialogue(self.profil)["echos"][0]["valide"])
        del self.profil["pieces"][ZONES[0]]
        self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO)[1], "")
        self.demander("conversation", **dict(REGLAGES, zones=[ZONES[1]]))
        self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO)[1], "")
        self.assertEqual(self.demander("oublier_echo", cle=echo["cle"])["echos"], [])

    def test_refus_si_profil_change_ou_dpapi_indisponible(self):
        self.demander("conversation", **REGLAGES)
        avant = self.fichier.read_bytes()
        self.actuel.side_effect = [self.profil, dict(self.profil, serveur="autre")]
        with self.assertRaises(Refus):
            self.demander("detecter_echo")
        self.assertEqual(self.fichier.read_bytes(), avant)
        with patch.object(dialogue, "_dpapi", side_effect=ErreurPC("test")):
            self.assertEqual(dialogue.contexte_dialogue(self.profil, ECHO), (dialogue._defaut(), ""))
        self.assertFalse(list(self.dossier.glob("*.part")))

    def test_demande_en_retard_ignoree_apres_nouvelle_detection(self):
        self.demander("detecter_echo")
        lecture = dialogue._lire

        def redemarrer(profil):
            etat = lecture(profil)
            self.demander("annuler_echo")
            self.demander("detecter_echo")
            return etat

        with patch.object(dialogue, "_lire", side_effect=redemarrer):
            self.assertFalse(dialogue.observer_echo(self.profil, ECHO))
        self.assertFalse(dialogue.etat_dialogue(self.profil)["candidat_echo"])
        self.assertTrue(dialogue.observer_echo(self.profil, AUTRE))
