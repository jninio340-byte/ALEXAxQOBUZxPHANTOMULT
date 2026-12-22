"""Écoute sortante des scripts d’un foyer sur le relais automatique Windows."""
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from http.client import HTTPConnection, HTTPException
import hashlib
import json
import os
from pathlib import Path
from queue import Empty, Full, Queue
import re
import secrets
import subprocess
import threading
import time

from connexion_pc import ErreurPC, MusicAssistant, adresse_privee, dossier_pc, node_pc
from lambda_function import Refus


_ETAT = "ecoute-ha.json"
_MESSAGES = {
    "inactif": "Écoute des scripts Home Assistant inactive.",
    "attente": "Connexion à Home Assistant en attente.",
    "acces": "Jeton refusé par Home Assistant. Vérifiez le compte et renouvelez l’accès.",
    "droits": "Abonnement refusé. Vérifiez les droits Home Assistant.",
    "actif": "Écoute des scripts Home Assistant active.",
    "refus": "Écoute active. Dernière commande refusée, vérifiez la pièce et le lecteur.",
}
_ERREURS = (ErreurPC, Refus, OSError, ValueError, TypeError, KeyError, AttributeError,
            subprocess.SubprocessError)


def _foyer(profil):
    liens = [profil.get(k) for k in ("adresse", "serveur", "skill", "compte", "qobuz")]
    return hashlib.sha256(json.dumps(liens).encode()).hexdigest()


def etat_ecoute(profil):
    """Ne pas confondre un ancien processus ou une autre installation avec le relais courant."""
    statut = "inactif"
    try:
        etat = json.loads((dossier_pc() / _ETAT).read_bytes())
        if (etat["foyer"] == _foyer(profil) and 0 <= time.time() - etat["date"] <= 45
                and etat["statut"] in _MESSAGES):
            statut = etat["statut"]
    except _ERREURS:
        pass
    return dict(en_ligne=statut in ("actif", "refus"), message=_MESSAGES[statut])


def _parametres(profil, configuration):
    cfg = configuration(profil)
    if not cfg or not cfg.get("codes"):
        return None
    adresse, port = cfg["adresse"], cfg["port"]
    if (not isinstance(adresse, str) or adresse != profil["adresse"] or adresse_privee(adresse) != adresse
            or not profil.get("serveur") or type(port) is not int or port not in (80, 8123)
            or not isinstance(cfg["jeton"], str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,8192}={0,2}", cfg["jeton"])
            or not isinstance(cfg["evenement"], str) or not re.fullmatch("studio_maison_[a-f0-9]{32}", cfg["evenement"])
            or not isinstance(cfg["codes"], list)
            or any(not isinstance(c, str) or not re.fullmatch("[a-f0-9]{64}", c) for c in cfg["codes"])):
        raise ErreurPC("Vérifiez la liaison Home Assistant.")
    return dict(adresse=adresse, port=port, jeton=cfg["jeton"], evenement=cfg["evenement"],
                codes=frozenset(cfg["codes"]), foyer=_foyer(profil))


def _decalage(cfg):
    """Mesurer l’heure de la VM sans toucher aux horloges ni élargir les 10 s."""
    connexion = HTTPConnection(cfg["adresse"], cfg["port"], timeout=4)
    debut = time.time()
    try:
        connexion.request("GET", "/api/", headers={"Authorization": "Bearer " + cfg["jeton"]})
        reponse = connexion.getresponse()
        fin = time.time()
        if reponse.status in (401, 403):
            return None
        if reponse.status != 200 or not 0 <= fin - debut <= 3:
            raise ErreurPC("Horloge Home Assistant non vérifiée.")
        horodatage = parsedate_to_datetime(reponse.getheader("Date"))
        if horodatage.tzinfo is None:
            raise ValueError
        # Date HTTP est tronquée à la seconde. Utiliser le milieu des intervalles.
        delta = round(1000 * (horodatage.timestamp() + 0.5 - (debut + fin) / 2))
        if abs(delta) > 300000:
            raise ErreurPC("Vérifiez les horloges Windows et Home Assistant.")
        return delta
    except (HTTPException, OSError, TypeError, ValueError, OverflowError):
        raise ErreurPC("Horloge Home Assistant non vérifiée.") from None
    finally:
        connexion.close()


def _accepter(message, codes, vus, decalage=0):
    """Revalider la fraîcheur après attente dans le tube et réserver l'identifiant avant l'ordre."""
    date, code, identifiant = message.get("date"), message.get("code"), message.get("id")
    if (type(date) is not int or abs(time.time() * 1000 + decalage - date) > 10000
            or not isinstance(code, str) or code not in codes
            or not isinstance(identifiant, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{16,64}", identifiant)):
        return False
    maintenant = time.monotonic()
    for cle, expiration in list(vus.items()):
        if expiration < maintenant:
            del vus[cle]
    # Une même automatisation HA peut émettre plusieurs ordres sous un
    # contexte commun. Bloquer uniquement la répétition du même événement.
    cle = (identifiant, code, date)
    if cle in vus or len(vus) >= 512:
        return False
    vus[cle] = maintenant + 25
    return True


def _lire(flux, file):
    try:
        while ligne := flux.readline(1025):
            if len(ligne) > 1024:
                return
            file.put_nowait(json.loads(ligne))
    except (OSError, ValueError, Full):
        pass
    finally:
        try:
            file.put_nowait(None)
        except Full:
            pass


class _Ecoute:
    def __init__(self, profil, arret, rattacher, configuration, executer):
        self.profil, self.arret, self.rattacher = profil, arret, rattacher
        self.configuration, self.executer = configuration, executer
        self.fin = threading.Event()
        self.chemin = arret.parent / _ETAT
        self.vus = {}  # Conserver les identifiants même si la connexion tombe.
        self.pause = 1

    def stop(self):
        return self.fin.is_set() or self.arret.exists()

    def publier(self, statut):
        try:
            if statut == "inactif":
                self.chemin.unlink(missing_ok=True)
            elif not self.stop():
                tmp = self.chemin.with_suffix("." + secrets.token_hex(8) + ".part")
                try:
                    tmp.write_text(json.dumps(dict(statut=statut, date=time.time(), foyer=_foyer(self.profil))),
                                   encoding="utf-8")
                    tmp.replace(self.chemin)
                finally:
                    tmp.unlink(missing_ok=True)
        except _ERREURS:
            pass  # Une panne du diagnostic ne doit pas influencer le lecteur.

    def parametres(self):
        return _parametres(self.profil.copy(), self.configuration)

    def connecter(self, cfg):
        node = node_pc()
        if not node:
            raise ErreurPC("Node.js indisponible.")
        # Refuser une autre VM avant de remettre le jeton HA au client WebSocket.
        serveur = self.profil["serveur"]
        if MusicAssistant(cfg["adresse"]).verifier_serveur(serveur) != serveur:
            raise ErreurPC("Serveur du foyer non reconnu.")
        if self.stop() or cfg != self.parametres():
            return "changement"
        decalage = _decalage(cfg)
        if decalage is None:
            return "acces"
        script = Path(__file__).with_name("evenements_ha.js").resolve()
        env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR")}
        with subprocess.Popen([node, str(script)], cwd=self.arret.parent, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as enfant:
            try:
                self.rattacher(enfant)
                donnees = {k: cfg[k] for k in ("adresse", "port", "jeton", "evenement")}
                donnees["decalage"] = decalage
                enfant.stdin.write(json.dumps(donnees).encode())
                enfant.stdin.close()
                file = Queue(maxsize=32)
                threading.Thread(target=_lire, args=(enfant.stdout, file), daemon=True).start()
                return self.traiter(enfant, file, cfg, decalage)
            finally:
                if enfant.poll() is None:
                    enfant.terminate()
                    try:
                        enfant.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        enfant.kill()

    def traiter(self, enfant, file, cfg, decalage=0):
        limite, controle, pret, statut = time.monotonic()+18, 0, False, "actif"
        horloge = time.monotonic() + 300
        while not self.stop() and time.monotonic() < limite:
            if time.monotonic() >= controle:
                if self.parametres() != cfg:
                    return "changement"
                controle = time.monotonic() + 2
            if time.monotonic() >= horloge:
                serveur = self.profil["serveur"]
                if MusicAssistant(cfg["adresse"]).verifier_serveur(serveur) != serveur:
                    return "changement"
                mesure = _decalage(cfg)
                if mesure is None:
                    return "acces"
                if abs(mesure - decalage) > 2500:
                    return "changement"
                horloge = time.monotonic() + 300
            try:
                message = file.get(timeout=0.25)
            except Empty:
                continue
            if message is None or enfant.poll() is not None:
                return {3: "acces", 4: "droits"}.get(enfant.wait(timeout=1), "attente")
            type_msg = message.get("type")
            if type_msg == "pret" or (pret and type_msg == "vivant"):
                self.pause, pret, limite = 1, True, time.monotonic()+40
                self.publier(statut)
            elif (pret and type_msg == "ordre" and _accepter(message, cfg["codes"], self.vus, decalage)):
                if cfg != self.parametres() or self.stop():
                    return "changement"
                try:
                    r = self.executer(self.profil.copy(), message["code"])
                    succes = r is not False and not (isinstance(r, dict) and r.get("ok") is False)
                except _ERREURS:
                    succes = False
                statut = "actif" if succes else "refus"
                self.publier(statut)
        return "attente"

    def attendre(self, cfg):
        restant = self.pause
        while restant > 0 and not self.stop():
            delai = min(restant, 2)
            if self.fin.wait(delai):
                return
            restant -= delai
            if restant:
                try:
                    if self.parametres() != cfg:
                        return  # Un nouveau serveur ou jeton ne doit pas attendre la reprise de l’ancien.
                except _ERREURS:
                    pass

    def boucle(self):
        derniere, interdit = None, None
        try:
            while not self.stop():
                try:
                    cfg = self.parametres()
                    if cfg != derniere:
                        derniere, interdit, self.pause = cfg, None, 1
                    if cfg is None:
                        self.publier("inactif")
                        self.fin.wait(2)
                        continue
                    if interdit:
                        # Ne pas multiplier les tentatives avec un accès refusé.
                        self.publier(interdit)
                        self.fin.wait(5)
                        continue
                    self.publier("attente")
                    statut = self.connecter(cfg)
                    if statut == "changement":
                        continue
                    if statut in ("acces", "droits"):
                        interdit = statut
                        continue
                except _ERREURS:
                    pass
                self.publier("attente")
                self.attendre(derniere)
                self.pause = min(60, self.pause * 2)
        finally:
            self.publier("inactif")


@contextmanager
def surveiller_ha(profil, arret, rattacher, configuration, executer):
    """Le service facultatif a son propre cycle de vie, indépendant du tunnel Alexa."""
    ecoute = _Ecoute(profil, arret, rattacher, configuration, executer)
    fil = threading.Thread(target=ecoute.boucle, name="StudioMaisonScriptsHA", daemon=True)
    fil.start()
    try:
        yield
    finally:
        ecoute.fin.set()
        fil.join(timeout=5)
