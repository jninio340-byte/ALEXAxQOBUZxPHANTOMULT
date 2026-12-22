"""Commandes Qobuz communes et destination Sendspin historique du PC."""
import hashlib
import re

from lambda_function import MEDIA, NAMES, VOLUME, Refus


_TRANSPORT = {"Pause": "pause", "Arreter": "stop", "Reprendre": "play",
              "Suivant": "next", "Precedent": "previous"}


def _valeur(intention, nom):
    champs = intention.get("slots")
    champ = champs.get(nom) if isinstance(champs, dict) else None
    valeur = champ.get("value") if isinstance(champ, dict) else None
    if not isinstance(valeur, str) or not valeur.isprintable():
        raise Refus("Précisez le nom recherché ou le volume souhaité.")
    return valeur.strip()


def verifier_destination(etat, lecteur_id, client_natif=None):
    """Vérifier l’identité et le routage, même pour la simple consultation du lecteur."""
    if (not isinstance(etat, dict) or etat.get("player_id") != lecteur_id
            or etat.get("provider") != "sendspin" or etat.get("type") != "player"
            or not isinstance(etat.get("device_info"), dict)
            or etat.get("active_output_protocol") not in (None, "native")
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


def commande_lecteur(appel, lecteur_id, qobuz_id, intention, plafond, *, lire, lieu, selection):
    """lire() récupère à chaque appel l’état d’une destination dont l’identité est vérifiée."""
    action = NAMES[intention["name"]][0]
    if (not isinstance(lecteur_id, str) or not lecteur_id.strip() or not lecteur_id.isprintable()
            or not isinstance(qobuz_id, str) or not re.fullmatch(r"qobuz--[a-zA-Z0-9_-]+", qobuz_id)
            or type(plafond) is not int or not 1 <= plafond <= 15):
        raise Refus("Vérifiez le lecteur, la source Qobuz et le plafond choisi.")

    if selection is not None and (action not in MEDIA or not isinstance(selection, str)
                                  or not re.fullmatch("[a-f0-9]{64}", selection)):
        raise Refus("Sélection Qobuz invalide.")
    if action in MEDIA:
        recherche = _valeur(intention, "recherche")
        _verifier_recherche(qobuz_id, MEDIA[action], recherche)
    if action == "Volume":
        valeur = _valeur(intention, "niveau")
        if not re.fullmatch(r"[0-9]{1,3}", valeur) or int(valeur) > plafond:
            raise Refus(f"Choisissez un volume de zéro à {plafond} pour cent.")
        niveau = int(valeur)

    volume = _verifier_lecteur(lire(), action, plafond)
    if action in MEDIA:
        uri = _rechercher(appel, qobuz_id, MEDIA[action], recherche, selection)
        # La recherche peut durer plusieurs secondes. Recontrôler la destination avant lecture.
        _verifier_lecteur(lire(), action, plafond)
        appel("player_queues/play_media", queue_id=lecteur_id, media=uri, option="replace")
        return f"Lecture Qobuz demandée {lieu}."
    if action in VOLUME:
        if action == "Monter":
            if volume >= plafond:
                raise Refus("Le plafond du lecteur est déjà atteint.")
            niveau = min(plafond, volume + 2)
        elif action == "Baisser":
            niveau = max(0, min(plafond, volume - 2))
        appel("players/cmd/volume_set", player_id=lecteur_id, volume_level=niveau)
        return f"Volume demandé {lieu}, {niveau} pour cent."
    appel("player_queues/" + _TRANSPORT[action], queue_id=lecteur_id)
    return f"Commande envoyée {lieu}."
