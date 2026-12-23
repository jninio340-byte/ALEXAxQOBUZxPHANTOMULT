"""Préférences de dialogue et associations Echo locales au foyer Windows."""
from contextlib import contextmanager
import json
import re
import secrets
import time

from connexion_pc import ErreurPC, _dpapi, charger_profil, dossier_pc
from lambda_function import Refus
from memoire_pc import _empreinte, _identite, _verrou
from modele_pieces import zones_actives
from pieces_pc import resume_pieces


_ERREURS = (Refus, ErreurPC, OSError, TypeError, KeyError, ValueError, AttributeError)
_DUREE = 90
_DUREE_PIECE = 45
_MAX_ATTENTES = 16
_CATEGORIES = (None, "Titre", "Artiste", "Album", "Playlist")
_APPAREIL = re.compile("[a-f0-9]{64}")
_CHANGE = "Le foyer ou ses pièces ont changé. Actualisez le tableau de bord."


def _defaut():
    return dict(enchainer=False, mode="aucun", reduction=60, reprise=True, delai=2, zones=[])


def _portee(profil):
    liens = [profil.get(k) for k in ("serveur", "skill", "qobuz")]
    if not all(isinstance(s, str) and s for s in liens):
        raise Refus("Associez le serveur, la skill et la source musicale.")
    compte = profil.get("compte")
    ma = (profil.get("acces_ma") or {}).get("compte")
    return dict(foyer=_empreinte(*liens), compte=_empreinte(compte) if compte else None,
                utilisateur=_empreinte(ma) if ma else None)


def _verifier(profil, dossier):
    if not (dossier / "lecteur.dpapi").is_file():
        raise Refus("Associez le serveur avant de régler la conversation.")
    actuel = charger_profil()
    if _portee(actuel) != _portee(profil) or any(
            actuel.get(k) != profil.get(k) for k in ("natif", "lecteur", "pieces", "zones_alexa", "modele_alexa")):
        raise Refus(_CHANGE)


def _charger(profil, chemin, liaison=False):
    portee = _portee(profil)
    if chemin.is_file():
        data = json.loads(_dpapi(chemin.read_bytes(), False))
        # La toute première association détermine le compte. Une fois connu,
        # ni un autre compte ni une autre instance ne peuvent reprendre sa place.
        if (data.get("foyer") == portee["foyer"]
                and all(data.get(k) == portee[k] or (liaison and data.get(k) is None)
                        for k in ("compte", "utilisateur"))):
            return data
    return dict(**portee, echos={})


@contextmanager
def _modifier(profil, liaison=False):
    dossier = dossier_pc()
    chemin = dossier / "dialogue.dpapi"
    with _verrou(dossier / "dialogue.lock") as libre:
        if not libre:
            raise Refus("Les réglages de conversation sont occupés. Réessayez.")
        _verifier(profil, dossier)
        etat = _charger(profil, chemin, liaison)
        avant = json.dumps(etat)
        yield etat
        apres = json.dumps(etat)
        if apres != avant:
            _verifier(profil, dossier)
            temporaire = dossier / ("dialogue-" + secrets.token_hex(8) + ".part")
            try:
                temporaire.write_bytes(_dpapi(apres.encode(), True))
                temporaire.replace(chemin)
            finally:
                temporaire.unlink(missing_ok=True)


def lier_dialogue(profil):
    """Lier les préférences préalables à la première connexion confirmée."""
    try:
        if not profil.get("compte") or not (dossier_pc() / "dialogue.dpapi").is_file():
            return
        with _modifier(profil, liaison=True) as etat:
            etat.update(_portee(profil))
    except _ERREURS:
        # Une configuration facultative ne doit pas bloquer le démarrage du relais.
        pass


def _attente(etat):
    attente = etat.get("attente")
    if attente and 0 <= time.time() - attente["debut"] < _DUREE:
        return attente
    return None


def _sorties(profil):
    return {p["zone"]: _identite(profil, p["zone"]) for p in resume_pieces(profil)}


def _valide(profil, echo, actives):
    return echo["zone"] in actives and _identite(profil, echo["zone"]) == echo["identite"]


def _cle_tour(profil, session, appareil):
    if (not profil.get("compte") or not isinstance(session, str) or not _APPAREIL.fullmatch(session)
            or appareil is not None and (not isinstance(appareil, str) or not _APPAREIL.fullmatch(appareil))):
        raise Refus("Vérifiez la session Alexa et l’appareil.")
    # Le simulateur sans identifiant d’Echo garde sa propre entrée, jamais un joker.
    return _empreinte(session, appareil)


def _attentes_piece(etat, maintenant):
    attentes = etat.get("attentes_piece", {})
    for cle, choix in list(attentes.items()):
        debut = choix.get("debut") if isinstance(choix, dict) else None
        if type(debut) not in (int, float) or not 0 <= maintenant - debut < _DUREE_PIECE:
            del attentes[cle]
    return attentes


def _preuve_piece(profil, zone, categorie):
    if (categorie not in _CATEGORIES or not isinstance(profil.get("modele_alexa"), dict)
            or not isinstance(zone, str) or zone not in zones_actives(profil)):
        raise Refus("Précisez une pièce synchronisée et le type de musique souhaité.")
    return _empreinte(_identite(profil, zone), categorie, profil["modele_alexa"], profil["zones_alexa"])


def retenir_piece(profil, session, appareil, zone, categorie=None):
    """Conserver uniquement la pièce et le type de recherche pour la prochaine réponse."""
    cle = _cle_tour(profil, session, appareil)
    preuve = _preuve_piece(profil, zone, categorie)
    with _modifier(profil) as etat:
        maintenant = time.time()
        attentes = _attentes_piece(etat, maintenant)
        attentes.pop(cle, None)
        while len(attentes) >= _MAX_ATTENTES:
            del attentes[next(iter(attentes))]
        attentes[cle] = dict(debut=maintenant, zone=zone, categorie=categorie, preuve=preuve)
        etat["attentes_piece"] = attentes
    return True


def prendre_piece(profil, session, appareil):
    """Consommer le choix sous verrou avant toute validation ou action sur le lecteur."""
    cle = _cle_tour(profil, session, appareil)
    if not (dossier_pc() / "dialogue.dpapi").is_file():
        return None
    with _modifier(profil) as etat:
        attentes = _attentes_piece(etat, time.time())
        choix = attentes.pop(cle, None)
        if not attentes:
            etat.pop("attentes_piece", None)
    if choix is None:
        return None
    zone, categorie = choix.get("zone"), choix.get("categorie")
    if "categorie" not in choix or choix.get("preuve") != _preuve_piece(profil, zone, categorie):
        raise Refus(_CHANGE)
    return zone, categorie


def _preferences(profil, etat):
    r = etat.get("conversation")
    if r is None:
        return _defaut()
    sorties = _sorties(profil)
    zones = [z for z, signature in r["zones"].items() if sorties.get(z) == signature]
    return dict(r, zones=zones, mode=r["mode"] if zones else "aucun")


def _lire(profil):
    chemin = dossier_pc() / "dialogue.dpapi"
    if chemin.is_file():
        with _verrou(chemin.with_suffix(".lock")) as libre:
            if not libre:
                raise Refus("Les réglages de conversation sont occupés. Réessayez.")
            return _charger(profil, chemin)
    return {"echos": {}}


def _public(profil, etat):
    attente = _attente(etat)
    # Seules des références opaques, jamais les empreintes des appareils.
    actives = set(zones_actives(profil))
    echos = [dict(cle=e["cle"], nom=e["nom"], zone=e["zone"], valide=_valide(profil, e, actives))
             for e in etat["echos"].values()]
    return dict(conversation=_preferences(profil, etat), echos=echos,
                attente_echo=bool(attente), candidat_echo=(attente or {}).get("cle", ""))


def etat_dialogue(profil):
    try:
        return _public(profil, _lire(profil))
    except _ERREURS:
        return dict(conversation=_defaut(), echos=[], attente_echo=False, candidat_echo="")


def contexte_dialogue(profil, appareil):
    """Retourner les options et la pièce de l’Echo ayant ouvert la skill."""
    try:
        etat = _lire(profil)
        echo = etat["echos"].get(appareil)
        zone = None
        if echo:
            # Un appareil connu qui a perdu sa pièce ne doit jamais pouvoir
            # agir sur la dernière pièce utilisée par un autre Echo.
            zone = echo["zone"] if _valide(profil, echo, zones_actives(profil)) else ""
        return _preferences(profil, etat), zone
    except _ERREURS:
        # Si la liste n’est pas lisible, une demande sans pièce ne peut pas
        # utiliser celle d’un autre appareil. Les ordres explicites restent permis.
        return _defaut(), "" if appareil else None


def observer_echo(profil, appareil):
    """Uniquement après vérification de la requête, de la skill et du compte Alexa."""
    if not profil.get("compte") or not isinstance(appareil, str) or not _APPAREIL.fullmatch(appareil):
        return False
    try:
        # Le fonctionnement normal n’écrit rien, même après expiration de la fenêtre.
        initiale = _attente(_lire(profil))
        if not initiale:
            return False
        with _modifier(profil) as etat:
            attente = _attente(etat)
            if not attente or attente["id"] != initiale["id"]:
                return False
            if "appareil" not in attente:
                attente.update(appareil=appareil, cle=secrets.token_hex(16))
            elif attente["appareil"] != appareil:
                # Deux appareils ont répondu. Une nouvelle détection est nécessaire.
                del etat["attente"]
                return False
        return True
    except _ERREURS:
        return False


def _reglages(profil, requete):
    r = {k: requete.get(k) for k in _defaut()}
    if (type(r["enchainer"]) is not bool or type(r["reprise"]) is not bool
            or r["mode"] not in ("aucun", "pause", "attenuation")
            or type(r["reduction"]) is not int or not 20 <= r["reduction"] <= 100
            or type(r["delai"]) is not int or not 0 <= r["delai"] <= 10):
        raise Refus("Vérifiez le mode, la réduction entre 20 et 100 % et le délai entre 0 et 10 secondes.")
    zones = r["zones"]
    sorties = _sorties(profil)
    if (not isinstance(zones, list) or not all(isinstance(z, str) and z in sorties for z in zones)
            or len(zones) != len(set(zones)) or (r["mode"] != "aucun" and not zones)):
        raise Refus("Choisissez les pièces concernées par l’interruption.")
    return dict(r, zones={z: sorties[z] for z in zones})


def _associer(profil, etat, requete):
    attente = _attente(etat)
    if not attente or not attente.get("cle") or attente["cle"] != requete.get("cle"):
        raise Refus("Détection expirée ou ambiguë. Détectez de nouveau un seul Echo.")
    nom, zone = requete.get("nom"), requete.get("zone")
    if not isinstance(nom, str) or not nom.isprintable() or not 1 <= len(nom.strip()) <= 48:
        raise Refus("Donnez un nom de 1 à 48 caractères à cet Echo.")
    nom = " ".join(nom.split())
    if zone not in zones_actives(profil):
        raise Refus("Choisissez une pièce synchronisée avec Alexa.")
    if attente["appareil"] in etat["echos"]:
        raise Refus("Cet Echo est déjà associé. Oubliez-le avant de le déplacer.")
    if any(e["nom"].casefold() == nom.casefold() for e in etat["echos"].values()):
        raise Refus("Choisissez un nom différent pour chaque Echo.")
    etat["echos"][attente["appareil"]] = dict(cle=secrets.token_hex(16), nom=nom, zone=zone,
                                              identite=_identite(profil, zone))
    del etat["attente"]
    return "Echo associé à la pièce " + zone + "."


def configurer_dialogue(profil, requete):
    """Valider les réglages envoyés par le bureau sans modifier le profil du relais."""
    action = requete.get("action")
    with _modifier(profil) as etat:
        if action == "conversation":
            etat["conversation"] = _reglages(profil, requete)
            message = "Réglages de conversation enregistrés."
        elif not profil.get("compte"):
            raise Refus("Démarrez d’abord le relais et vérifiez le compte Alexa.")
        elif action == "detecter_echo":
            if not zones_actives(profil):
                raise Refus("Synchronisez d’abord une pièce avec Alexa.")
            etat["attente"] = dict(debut=time.time(), id=secrets.token_hex(16))
            message = "Dites « Alexa, Studio Maison » sur un seul Echo dans les 90 secondes."
        elif action == "annuler_echo":
            etat.pop("attente", None)
            message = "Détection annulée."
        elif action == "associer_echo":
            message = _associer(profil, etat, requete)
        elif action == "oublier_echo":
            appareil = next((a for a, e in etat["echos"].items() if e["cle"] == requete.get("cle")), None)
            if not appareil:
                raise Refus("Cet Echo n’est pas associé au foyer.")
            del etat["echos"][appareil]
            message = "Association de l’Echo supprimée."
        else:
            raise Refus("Réglage de conversation inconnu.")
        return dict(ok=True, message=message, **_public(profil, etat))
