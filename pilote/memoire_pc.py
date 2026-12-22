"""Mémoire vocale privée et arrêts programmés de la session Windows du foyer."""
from contextlib import contextmanager
import errno
import hashlib
import json
import math
import os
import secrets
import threading
import time

from connexion_pc import ErreurPC, MusicAssistant, _dpapi, charger_profil, dossier_pc
from lambda_function import Refus
from pieces_pc import _cible, _verifier_file, destination


_GRACE = 60
_INTERVALLE = 2
_ERREURS = (Refus, ErreurPC, OSError, KeyError, TypeError, AttributeError, ValueError)


@contextmanager
def _verrou(chemin, attente=0.5):
    """Verrou distinct de session.lock, partagé par le relais et le bureau."""
    with chemin.open("a+b") as fichier:
        fichier.seek(0)
        if os.name == "nt":
            import msvcrt
            def verrouiller():
                msvcrt.locking(fichier.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            def verrouiller():
                fcntl.flock(fichier, fcntl.LOCK_EX | fcntl.LOCK_NB)

        limite = time.monotonic() + attente
        while True:
            try:
                verrouiller()
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                if time.monotonic() >= limite:
                    yield False
                    return
                time.sleep(0.02)
        # La fermeture du descripteur libère le verrou, même en cas d’exception.
        yield True


def _empreinte(*donnees):
    return hashlib.sha256(json.dumps(donnees, sort_keys=True).encode()).hexdigest()


def _foyer(profil):
    portee = [profil.get(k) for k in ("serveur", "skill", "compte", "qobuz")]
    if not all(isinstance(s, str) and s for s in portee):
        raise Refus("Vérifiez l’association du compte Alexa à ce foyer.")
    return _empreinte(*portee)


def _identite(profil, zone):
    piece, lecteur = _cible(profil, zone)
    natif = profil.get("natif") if piece["cle"] == "pc" else None
    return _empreinte(zone, lecteur, piece["cle"], natif)


def _verifier_profil(profil, dossier):
    if not (dossier / "lecteur.dpapi").is_file():
        raise Refus("Associez ce foyer dans Studio Maison.")
    courant = charger_profil()
    if _foyer(courant) != _foyer(profil) or any(
            courant.get(k) != profil.get(k) for k in ("natif", "lecteur", "pieces", "zones_alexa")):
        raise Refus("Le foyer ou ses pièces ont changé. Vérifiez la configuration.")


def _charger(profil, fichier):
    foyer = _foyer(profil)
    if fichier.is_file():
        etat = json.loads(_dpapi(fichier.read_bytes(), False))
        if etat.get("foyer") == foyer:
            return etat
    return {"foyer": foyer, "arrets": {}}


def _lire(profil):
    dossier = dossier_pc()
    fichier = dossier / "memoire.dpapi"
    if not fichier.is_file():
        return {"arrets": {}}
    with _verrou(dossier / "memoire.lock") as libre:
        if not libre:
            raise Refus("La mémoire du foyer est occupée. Réessayez.")
        return _charger(profil, fichier)


@contextmanager
def _modifier(profil):
    dossier = dossier_pc()
    _verifier_profil(profil, dossier)
    with _verrou(dossier / "memoire.lock") as libre:
        if not libre:
            raise Refus("La mémoire du foyer est occupée. Réessayez.")
        etat = _charger(profil, dossier / "memoire.dpapi")
        avant = json.dumps(etat)
        yield etat
        apres = json.dumps(etat)
        if avant == apres:
            return
        _verifier_profil(profil, dossier)
        temporaire = dossier / ("memoire-" + secrets.token_hex(8) + ".part")
        try:
            temporaire.write_bytes(_dpapi(apres.encode(), True))
            temporaire.replace(dossier / "memoire.dpapi")
        finally:
            temporaire.unlink(missing_ok=True)


def memoriser(profil, zone):
    """Une panne de mémoire ne doit pas faire répéter un ordre musical déjà envoyé."""
    try:
        with _modifier(profil) as etat:
            etat["derniere"] = [zone, _identite(profil, zone)]
    except _ERREURS:
        return False
    return True


def derniere_piece(profil):
    try:
        zone, signature = _lire(profil)["derniere"]
        if signature == _identite(profil, zone):
            return zone
    except _ERREURS:
        pass
    return None


def _lecture(profil, zone):
    """Ne pas confondre une file historique avec la source qui joue réellement."""
    _, lecteur = _cible(profil, zone)
    service = MusicAssistant(profil["adresse"], profil["jeton"], delai=4)
    service.verifier_serveur(profil["serveur"])
    _verifier_file(service, lecteur, profil["qobuz"], "Arreter")
    joueur = destination(service, profil, zone)
    if joueur.get("playback_state") != "playing" or joueur.get("active_source") != lecteur:
        raise Refus("Lancez d’abord un titre Qobuz dans cette pièce.")
    return service, lecteur


def _surveillance_active():
    chemin = dossier_pc() / "minuteries.lock"
    if chemin.is_file():
        with _verrou(chemin, 0) as libre:
            return not libre
    return False


def programmer(profil, zone, minutes):
    if type(minutes) is not int or not 1 <= minutes <= 180:
        raise Refus("Choisissez une durée de 1 à 180 minutes.")
    if not (profil.get("natif") or profil.get("pieces")) or not _surveillance_active():
        raise Refus("Démarrez le relais automatique de Studio Maison 1.3 pour utiliser une minuterie.")
    _verifier_profil(profil, dossier_pc())
    _lecture(profil, zone)
    with _modifier(profil) as etat:
        maintenant = time.time()
        etat["arrets"][zone] = dict(sortie=_identite(profil, zone), id=secrets.token_hex(8),
                                    debut=maintenant, fin=maintenant + minutes * 60)
    return f"Arrêt programmé dans la pièce {zone} dans {minutes} minute" + ("." if minutes == 1 else "s.")


def annuler(profil, zone):
    _identite(profil, zone)
    with _modifier(profil) as etat:
        retire = etat["arrets"].pop(zone, None)
    return f"Minuterie annulée pour {zone}." if retire else f"Aucune minuterie pour {zone}."


def _valide(profil, zone, alarme, maintenant):
    try:
        return (alarme["debut"] <= maintenant <= alarme["fin"] + _GRACE
                and 60 <= alarme["fin"] - alarme["debut"] <= 180 * 60
                and alarme["sortie"] == _identite(profil, zone))
    except _ERREURS:
        return False


def minuteries(profil):
    """Durées en minutes entières. Ne jamais exposer les identifiants de sortie."""
    try:
        maintenant = time.time()
        return {zone: math.ceil((a["fin"] - maintenant) / 60)
                for zone, a in _lire(profil)["arrets"].items()
                if _valide(profil, zone, a, maintenant) and a["fin"] > maintenant}
    except _ERREURS:
        return {}


def verifier_minuteries(profil, interrompu=lambda: False):
    """Revalider la file de la pièce à échéance, puis consommer l'ordre une seule fois."""
    prochain = math.inf
    for zone, alarme in _lire(profil)["arrets"].items():
        if interrompu():
            return math.inf
        maintenant = time.time()
        cible = None
        if _valide(profil, zone, alarme, maintenant):
            if maintenant < alarme["fin"]:
                prochain = min(prochain, alarme["fin"])
                continue
            try:
                _verifier_profil(profil, dossier_pc())
                cible = _lecture(profil, zone)
            except (ErreurPC, OSError):
                # Nouvelle tentative de lecture seulement en cas de panne transitoire.
                prochain = min(prochain, maintenant + _INTERVALLE)
                continue
            except Refus:
                pass  # identité, état, groupe ou source modifiés, abandon de l’arrêt
        with _modifier(profil) as etat:
            if etat["arrets"].get(zone) != alarme:
                continue  # remplacée ou annulée pendant la vérification
            del etat["arrets"][zone]
        # Ne pas réessayer une écriture dont la réponse aurait été perdue.
        if cible and not interrompu() and _valide(profil, zone, alarme, time.time()):
            service, lecteur = cible
            try:
                service("player_queues/stop", queue_id=lecteur)
            except (ErreurPC, OSError):
                pass
    return prochain


@contextmanager
def surveiller_minuteries(profil, arret):
    """Le fil reste dans le processus du relais, y compris pendant une reprise réseau."""
    termine = threading.Event()
    fichier = arret.parent / "memoire.dpapi"

    def interrompu():
        return termine.is_set() or arret.exists()

    def surveiller():
        version, prochain = None, math.inf
        while not termine.wait(_INTERVALLE):
            try:
                if interrompu():
                    break
                if not fichier.is_file():
                    version = None
                    continue
                # La mémoire est remplacée atomiquement. Ne la déchiffrer
                # qu’à une modification du bureau, une commande ou une échéance.
                info = fichier.stat()
                actuelle = (info.st_ino, info.st_mtime_ns, info.st_size, _foyer(profil))
                if actuelle != version or time.time() >= prochain:
                    prochain = verifier_minuteries(profil.copy(), interrompu)
                    version = actuelle
            except _ERREURS:
                # Le superviseur audio ne dépend pas du fichier de mémoire.
                continue

    with _verrou(arret.parent / "minuteries.lock", 0) as libre:
        if not libre:
            raise ErreurPC("Un autre relais surveille déjà les minuteries du foyer.")
        fil = threading.Thread(target=surveiller, daemon=True, name="StudioMaisonMinuteries")
        fil.start()
        try:
            yield
        finally:
            termine.set()
            fil.join(timeout=6)
