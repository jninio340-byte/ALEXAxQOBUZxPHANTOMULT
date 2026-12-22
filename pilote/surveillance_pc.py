"""Reprise de la VM, du lecteur et du tunnel de développement après une coupure."""
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import time

from acces_pc import assurer_acces
from connexion_pc import ErreurPC, MusicAssistant, adresse_privee, dossier_pc, enregistrer_profil
from console_pc import restaurer, verifier_routage
from ecoute_ha import surveiller_ha
from interruption_pc import surveiller_interruptions
from lambda_function import Refus
from memoire_pc import surveiller_minuteries
from pieces_pc import resume_pieces
from sendspin_pc import demarrer, verifier_sortie
from smart_home import configuration_ecoute, executer_script


def adresse_vm():
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = Path(__file__).resolve().parents[1] / "windows/Reprendre-Studio.ps1"
    resultat = subprocess.run(
        [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
         "RemoteSigned", "-File", str(script)], timeout=65, capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    sortie = resultat.stdout.decode("ascii", "replace").strip()
    if resultat.returncode or not sortie.startswith("STUDIO_IP="):
        raise ErreurPC("En attente de la VM et de Music Assistant.")
    return adresse_privee(sortie.removeprefix("STUDIO_IP="))


def publier_etat(phase, essais, acces=True):
    # Aucun nom de musique, identifiant, secret ni adresse de tunnel dans le diagnostic.
    dossier = dossier_pc()
    donnees = {"etat": phase, "maj": datetime.now().astimezone().isoformat(timespec="seconds"),
               "connexions": essais, "entretien_acces": acces}
    tmp = dossier / "automatique.part"
    tmp.write_text(json.dumps(donnees), encoding="utf-8")
    tmp.replace(dossier / "automatique.json")


def reseau_seul(profil):
    if not profil.get("pieces"):
        return False
    try:
        pieces = resume_pieces(profil)
    except Refus as erreur:
        raise ErreurPC(str(erreur)) from None
    return bool(pieces) and all(piece["cle"] != "pc" for piece in pieces)


class Surveillance:
    def __init__(self, profil, rattacher):
        self.profil = profil
        self.rattacher = rattacher
        self.arret = dossier_pc() / "arreter"
        self.lecteur = None
        self.vm_a_verifier = True
        self.connexions = 0
        self.acces = True
        self.entretien = 0
        self.prochain_controle = 0
        self.depuis = None
        self.routage = False
        self.sonde = 0
        self.delai_sonde = 20

    def etat(self, message):
        publier_etat(message, self.connexions, self.acces)

    def attendre(self, secondes):
        limite = time.monotonic() + secondes
        while time.monotonic() < limite and not self.arret.exists():
            time.sleep(1)

    def verifier_audio(self):
        p = self.profil
        ip = (adresse_vm() if self.vm_a_verifier and not p.get("serveur_externe")
              else p["adresse"])
        service = MusicAssistant(ip, p["jeton"])
        try:
            service.verifier_serveur(p["serveur"])
        except ErreurPC:
            self.vm_a_verifier = True
            raise
        self.vm_a_verifier = False
        if ip != p["adresse"]:
            # Ne déplacer les accès qu’après vérification de la MAC et de l’instance MA.
            enregistrer_profil(dict(p, adresse=ip))
            p["adresse"] = ip
            if self.lecteur and self.lecteur.poll() is None:
                self.lecteur.terminate()
                self.lecteur.wait(timeout=5)
        if time.monotonic() >= self.entretien:
            try:
                assurer_acces(p)
                self.acces = True
            except ErreurPC:
                self.acces = False
            self.entretien = time.monotonic() + (86400 if self.acces else 3600)
            service = MusicAssistant(ip, p["jeton"])
            service.verifier_serveur(p["serveur"])
        if self.arret.exists():
            raise ErreurPC("Arrêt demandé.")
        if reseau_seul(p):
            # Les pièces peuvent être éteintes indépendamment. Le pilote
            # vérifie la destination et le plafond à chaque commande.
            return
        natif = p["natif"]
        if self.lecteur is None or self.lecteur.poll() is not None:
            self.lecteur = demarrer(ip, natif["sortie"], self.rattacher)
            self.attendre(3)
        verifier_sortie(natif)
        lecteur = service("players/get", player_id=natif["lecteur"])
        if (not lecteur or not lecteur.get("available") or lecteur.get("needs_setup")
                or lecteur.get("provider") != "sendspin" or lecteur.get("player_id") != natif["lecteur"]
                or (lecteur.get("device_info", {}).get("identifiers") or {}).get("uuid") != natif["client"]):
            raise ErreurPC("Lecteur non disponible.")

    def connecte(self):
        self.connexions += 1
        self.depuis = time.monotonic()
        self.prochain_controle = self.depuis + 20
        self.routage = False
        self.sonde = 0
        self.delai_sonde = 20
        self._confirmer_amazon()

    def _confirmer_amazon(self):
        # Le simulateur peut garder l'ancienne URL en cache après une mise à jour réussie.
        # Conserver le tunnel et espacer les essais, sans modifier le mode Test du compte.
        if not self.routage and time.monotonic() >= self.sonde:
            self.etat("vérification du routage Amazon")
            try:
                self.routage = verifier_routage(self.profil)
            except (ErreurPC, KeyError, TypeError, ValueError, AttributeError):
                self.routage = False
            self.sonde = time.monotonic() + self.delai_sonde
            self.delai_sonde = min(self.delai_sonde * 2, 900)
            if self.routage:
                print("Studio Maison connecté. Mode automatique sans minuterie.", flush=True)
        self.etat("connecté" if self.routage else "attente du routage Amazon")

    def surveiller_audio(self):
        if time.monotonic() < self.prochain_controle:
            return
        self.prochain_controle = time.monotonic() + 20
        try:
            self.verifier_audio()
        except (ErreurPC, OSError, ValueError, subprocess.SubprocessError):
            # La file et l’URL Alexa ne doivent pas changer avec une perte temporaire du lecteur.
            self.etat("attente du lecteur ou du serveur")
        else:
            self._confirmer_amazon()

    def executer(self, session):
        if "pieces" in self.profil and not self.profil["pieces"]:
            self.etat("lecteur autonome à associer")
            raise ErreurPC("Affectez au moins un lecteur dans Pièces.")
        if not self.profil.get("natif") and not reseau_seul(self.profil):
            self.etat("lecteur autonome à associer")
            raise ErreurPC("Associez le lecteur autonome avant le démarrage automatique.")
        try:
            with (surveiller_minuteries(self.profil, self.arret),
                  surveiller_interruptions(self.profil, self.arret),
                  surveiller_ha(self.profil, self.arret, self.rattacher, configuration_ecoute, executer_script)):
                self._boucle(session)
        except KeyboardInterrupt:
            self.arret.touch()
            raise
        finally:
            # Arrêt explicite, même pendant une attente de reconnexion. Lors
            # d'une coupure ou d'une fermeture Windows, garder l'URL fixe.
            if self.arret.exists():
                try:
                    if self.profil.get("tunnel") and self.profil.get("temporaire"):
                        restaurer(self.profil)
                finally:
                    self.etat("restauration à vérifier" if self.profil.get("temporaire") else "arrêté")

    def _boucle(self, session):
        pause = 5
        while not self.arret.exists():
            self.depuis = None
            self.etat("préparation du lecteur")
            try:
                self.verifier_audio()
                if self.arret.exists():
                    break
                if self.profil.get("alexa_desactivee"):
                    # Les lecteurs Windows et les scripts HA sont indépendants
                    # de la skill. Ne jamais réouvrir son tunnel après un retrait.
                    self.etat("lecture locale")
                    self.attendre(20)
                    continue
                self.etat("connexion à Alexa")
                session(self.profil, None, self.rattacher, self)
            except (ErreurPC, OSError, ValueError, subprocess.SubprocessError):
                if self.arret.exists():
                    break
                if self.depuis is not None and time.monotonic() - self.depuis >= 60:
                    pause = 5
                self.etat("reconnexion en attente")
                self.attendre(pause)
                pause = min(pause * 2, 180)
