"""Commandes Qobuz communes et destination Sendspin historique du PC."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import re
from typing import Callable

from connexion_pc import ErreurPC
from lambda_function import MEDIA, NAMES, VOLUME, Refus


_TRANSPORT = {"Pause": "pause", "Arreter": "stop", "Reprendre": "play",
              "Suivant": "next", "Precedent": "previous"}


@dataclass(frozen=True)
class Cible:
    zone: str
    lecteur: str
    plafond: int
    lire: Callable[[], dict]
    lieu: str
    maximum: int = 15


def _valeur(intention, nom):
    champs = intention.get("slots")
    champ = champs.get(nom) if isinstance(champs, dict) else None
    valeur = champ.get("value") if isinstance(champ, dict) else None
    if not isinstance(valeur, str) or not valeur.isprintable():
        raise Refus("Précisez le nom recherché ou le volume souhaité.")
    return valeur.strip()


def _sortie_pc(etat, client_natif):
    actif = etat.get("active_output_protocol")
    if actif in (None, "native"):
        return True
    # MA 2.11 peut indiquer l'UUID Sendspin pendant la lecture et la pause.
    # N'accepter alors que l'unique sortie du client déjà appairé.
    sorties = etat.get("output_protocols")
    return (isinstance(client_natif, str) and bool(client_natif.strip())
            and actif == client_natif and etat.get("volume_control") in (client_natif, "native")
            and isinstance(sorties, list) and len(sorties) == 1 and isinstance(sorties[0], dict)
            and sorties[0].get("output_protocol_id") == client_natif
            and sorties[0].get("protocol_domain") == "sendspin"
            and sorties[0].get("available") is True)


def verifier_destination(etat, lecteur_id, client_natif=None):
    """Vérifier l’identité et le routage, même pour la simple consultation du lecteur."""
    if (not isinstance(etat, dict) or etat.get("player_id") != lecteur_id
            or etat.get("provider") != "sendspin" or etat.get("type") != "player"
            or not isinstance(etat.get("device_info"), dict)
            or not _sortie_pc(etat, client_natif)
            or etat.get("available") is not True or etat.get("enabled", True) is not True
            or etat.get("needs_setup")):
        raise Refus("Le lecteur du PC est indisponible.")
    appareil = etat["device_info"]
    if client_natif is not None:
        if (not client_natif or appareil.get("model") != "sendspin-cli"
                or appareil.get("manufacturer") != "sendspin-cpp-cli"
                or (appareil.get("identifiers") or {}).get("uuid") != client_natif):
            raise Refus("Le lecteur autonome ne correspond pas au PC associé.")
    elif appareil.get("model") not in ("Web Player", "Web Browser"):
        raise Refus("Vérifiez le lecteur Web du PC.")
    verifier_routage(etat, lecteur_id)


def verifier_routage(etat, lecteur_id):
    """Ne pas démarrer ou contrôler un groupe ou une file externe."""
    if (etat.get("synced_to") or etat.get("active_group")
            or etat.get("group_members", []) not in ([], [lecteur_id])
            or etat.get("static_group_members", []) not in ([], [lecteur_id])):
        raise Refus("Dégroupez le lecteur avant de le commander.")
    if etat.get("active_source") not in (None, lecteur_id):
        raise Refus("La source active ne correspond pas à la file du lecteur.")


def _verifier_lecteur(etat, action, plafond):
    volume = etat.get("volume_level")
    if action not in ("Pause", "Arreter"):
        if type(volume) is not int or not 0 <= volume <= 100:
            raise Refus("Le volume du lecteur est inconnu.")
        if volume > plafond and action not in ("Baisser", "Volume"):
            raise Refus("Baissez d’abord le volume du lecteur.")
    if action == "Reprendre" and etat.get("playback_state") != "paused":
        raise Refus("Le lecteur n’est pas en pause.")
    return volume


def _verifier_recherche(qobuz_id, genre, recherche):
    if (not isinstance(qobuz_id, str) or not re.fullmatch(r"qobuz--[a-zA-Z0-9_-]+", qobuz_id)
            or genre not in MEDIA.values()):
        raise Refus("Vérifiez la source Qobuz et le type de recherche.")
    if (not isinstance(recherche, str) or not recherche.isprintable()
            or not 1 <= len(recherche.strip()) <= 120 or recherche.strip().isnumeric()
            or any(c in recherche for c in "/\\:") or recherche.strip().startswith(".")):
        raise Refus("Donnez un nom de titre, d’artiste, d’album ou de playlist.")


def uri_qobuz(resultat, qobuz_id, genre):
    """Seule une URI provenant de l’instance associée et de son objet vérifié est utilisable."""
    if (not isinstance(resultat, dict) or resultat.get("provider") != qobuz_id
            or resultat.get("media_type") != genre or resultat.get("is_playable", True) is not True):
        return None
    identifiant = resultat.get("item_id")
    if not isinstance(identifiant, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", identifiant):
        return None
    uri = resultat.get("uri")
    sources = resultat.get("provider_mappings")
    if (uri == f"{qobuz_id}://{genre}/{identifiant}" and isinstance(sources, list)
            and any(isinstance(s, dict) and s.get("provider_domain") == "qobuz"
                    and s.get("provider_instance") == qobuz_id and s.get("item_id") == identifiant
                    and s.get("available", True) is True for s in sources)):
        return uri
    return None


def resultats_qobuz(appel, qobuz_id, genre, recherche, limite=8):
    """Ne proposer que les objets dont l’identité et le fournisseur sont vérifiés."""
    _verifier_recherche(qobuz_id, genre, recherche)
    recherche = recherche.strip()
    reponse = appel("music/search", search_query=recherche, media_types=[genre],
                    providers=[qobuz_id], limit=limite)
    choix = reponse.get(genre + "s") if isinstance(reponse, dict) else None
    if not isinstance(choix, list):
        raise Refus("Réponse de recherche Music Assistant invalide.")
    for resultat in choix[:limite]:
        uri = uri_qobuz(resultat, qobuz_id, genre)
        if uri:
            cle = hashlib.sha256((recherche + "\n" + uri).encode("utf-8")).hexdigest()
            yield cle, resultat


def _rechercher(appel, qobuz_id, genre, recherche, selection=None):
    limite = 8 if selection is not None else 5
    for cle, resultat in resultats_qobuz(appel, qobuz_id, genre, recherche, limite):
        if selection is None or cle == selection:
            return resultat["uri"]
    if selection is not None:
        raise Refus("Cette sélection a changé. Relancez la recherche Qobuz.")
    raise Refus("Aucun résultat disponible sur la source Qobuz du foyer.")


def commande_pc(appel, lecteur_id, qobuz_id, intention, plafond=5, *, client_natif=None,
                selection=None) -> str:
    """Interpréter une intention Alexa. Seule la configuration locale désigne la sortie."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES:
        raise Refus("Commande musicale inconnue.")
    action, zone = NAMES[nom]
    if action == "Transferer" or zone != "Salon":
        raise Refus("En mode PC, seul le salon est disponible. Les transferts sont désactivés.")
    if type(plafond) is not int or not 1 <= plafond <= 5:
        raise Refus("Le plafond du PC doit être compris entre 1 et 5 pour cent.")

    def lire():
        etat = appel("players/get", player_id=lecteur_id)
        verifier_destination(etat, lecteur_id, client_natif)
        return etat

    return commande_lecteur(appel, lecteur_id, qobuz_id, intention, plafond,
                            lire=lire, lieu="sur le PC", selection=selection)


def commande_lecteur(appel, lecteur_id, qobuz_id, intention, plafond, *, lire, lieu, selection, maximum=15):
    """Une seule file MA, dont l'identité est vérifiée par lire()."""
    cible = Cible(lieu, lecteur_id, plafond, lire, lieu, maximum)
    return commande_lecteurs(appel, qobuz_id, intention, [cible], selection)


def _verifier_cibles(cibles, action, echecs):
    """Lire toutes les destinations avant l'envoi. Seuls arrêt et pause restent prioritaires."""
    volumes = {}
    for cible in cibles:
        try:
            volumes[cible.lecteur] = _verifier_lecteur(cible.lire(), action, cible.plafond)
        except (ErreurPC, Refus, OSError) as exc:
            if len(cibles) == 1:
                raise
            if action not in ("Pause", "Arreter"):
                message = str(exc) if isinstance(exc, (ErreurPC, Refus)) else "Vérifiez le lecteur."
                raise Refus(f"{cible.zone} — {message} Aucune commande envoyée.") from None
            echecs.append(cible.zone)
    return volumes


def _diffuser(appel, action, cibles, echecs, uri):
    """Un appel HTTP indépendant par file, sans regrouper les appareils ni rejouer un ordre."""
    def envoyer(cible):
        if action in MEDIA:
            appel("player_queues/play_media", queue_id=cible.lecteur, media=uri, option="replace")
        else:
            appel("player_queues/" + _TRANSPORT[action], queue_id=cible.lecteur)

    if len(cibles) == 1:
        envoyer(cibles[0])
        lieu = cibles[0].lieu
    else:
        # MusicAssistant ouvre une connexion par requête et partage une échéance
        # absolue entre elles. Le démarrage rapproché n’est pas synchronisé.
        with ThreadPoolExecutor() as pool:
            ordres = {c.zone: pool.submit(envoyer, c) for c in cibles if c.zone not in echecs}
            for zone, ordre in ordres.items():
                try:
                    ordre.result()
                except (ErreurPC, Refus, OSError):
                    echecs.append(zone)
        if echecs:
            nombre = len(cibles) - len(echecs)
            detail = ", ".join(echecs[:4]) + ("…" if len(echecs) > 4 else "")
            raise Refus(f"Envois confirmés pour {nombre} sur {len(cibles)}. "
                        f"Vérifiez séparément {detail} avant de réessayer.")
        lieu = f"dans {len(cibles)} pièces"
    if action in MEDIA:
        return f"Lecture Qobuz demandée {lieu}."
    return f"Commande envoyée {lieu}."


def commande_lecteurs(appel, qobuz_id, intention, cibles, selection=None):
    """Résoudre une seule URI puis contrôler toutes les sorties avant le premier envoi."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES or NAMES[nom][0] == "Transferer":
        raise Refus("Choisissez une commande disponible sur ces lecteurs.")
    action = NAMES[nom][0]
    if (not cibles or not isinstance(qobuz_id, str) or not re.fullmatch(r"qobuz--[a-zA-Z0-9_-]+", qobuz_id)
            or any(not isinstance(c.lecteur, str) or not c.lecteur.strip() or not c.lecteur.isprintable()
                   or type(c.maximum) is not int or c.maximum not in (5, 15, 20, 100)
                   or type(c.plafond) is not int or not 1 <= c.plafond <= c.maximum for c in cibles)
            or len({c.lecteur for c in cibles}) != len(cibles)):
        raise Refus("Vérifiez le lecteur, la source Qobuz et le plafond choisi.")
    if action in VOLUME and len(cibles) != 1:
        raise Refus("Réglez le volume d’une seule pièce à la fois.")

    if selection is not None and (action not in MEDIA or not isinstance(selection, str)
                                  or not re.fullmatch("[a-f0-9]{64}", selection)):
        raise Refus("Sélection Qobuz invalide.")
    if action in MEDIA:
        recherche = _valeur(intention, "recherche")
        _verifier_recherche(qobuz_id, MEDIA[action], recherche)
    if action in VOLUME:
        cible = cibles[0]
        plafond = cible.plafond
    if action == "Volume":
        valeur = _valeur(intention, "niveau")
        if not re.fullmatch(r"[0-9]{1,3}", valeur) or int(valeur) > plafond:
            raise Refus(f"Choisissez un volume de zéro à {plafond} pour cent.")
        niveau = int(valeur)

    echecs = []
    volumes = _verifier_cibles(cibles, action, echecs)
    uri = None
    if action in MEDIA:
        uri = _rechercher(appel, qobuz_id, MEDIA[action], recherche, selection)
        # La recherche peut durer plusieurs secondes. Recontrôler toutes les pièces.
        _verifier_cibles(cibles, action, echecs)
    if action in VOLUME:
        volume = volumes[cible.lecteur]
        if action == "Monter":
            if volume >= plafond:
                raise Refus("Le plafond du lecteur est déjà atteint.")
            niveau = min(plafond, volume + 2)
        elif action == "Baisser":
            niveau = max(0, min(plafond, volume - 2))
        appel("players/cmd/volume_set", player_id=cible.lecteur, volume_level=niveau)
        return f"Volume demandé {cible.lieu}, {niveau} pour cent."
    return _diffuser(appel, action, cibles, echecs, uri)
