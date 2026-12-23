"""Passer une file Qobuz entre deux lecteurs individuels du serveur déjà identifié."""
import re

from connexion_pc import ErreurPC
from lambda_function import Refus
from pieces_pc import (_affectations, _cible, _identite, _titre_qobuz, _valide,
                       _volume, verifier_joueur)


_SOURCE = "Lancez d’abord une file Qobuz dans la pièce de départ."
_CIBLE = "Vérifiez la lecture de la pièce de destination dans Music Assistant."
_CHANGEMENT = "La lecture de destination a changé. Vérifiez les deux pièces avant de réessayer."
_CONTENU = "Le transfert exige une file composée uniquement de titres de la source Qobuz associée."


def _lecteurs(service, profil, depart, arrivee):
    etats = service("players/all", return_disabled=True, return_unavailable=True)
    if not isinstance(etats, list):
        raise Refus("Vérifiez les lecteurs du foyer.")
    joueurs = {p["player_id"]: p for p in etats if isinstance(p, dict) and _valide(p.get("player_id"))}
    origine, cible = depart[1], arrivee[1]
    if len(joueurs) != len(etats) or origine not in joueurs or cible not in joueurs:
        raise Refus("Un des lecteurs sélectionnés est absent ou ambigu.")
    for piece, lecteur in (depart, arrivee):
        joueur = verifier_joueur(profil, piece, lecteur, joueurs[lecteur])
        if joueur.get("powered") is False or joueur.get("announcement_in_progress"):
            raise Refus("Allumez les deux lecteurs et attendez la fin des annonces.")
        if not 0 <= _volume(joueur) <= piece["plafond"]:
            raise Refus("Vérifiez les volumes et les plafonds des deux pièces avant le transfert.")
    if joueurs[origine].get("playback_state") == "paused":
        raise Refus("Reprenez la lecture dans la pièce de départ avant le transfert.")
    if (joueurs[origine].get("playback_state") != "playing"
            or joueurs[origine].get("active_source") != origine):
        raise Refus(_SOURCE)
    etat = joueurs[cible].get("playback_state")
    if etat == "playing" and profil.get("transfert_en_cours") is not True:
        raise Refus("La destination joue déjà de la musique. Mettez-la en pause avant le transfert.")
    if etat not in ("idle", "paused", "playing"):
        raise Refus(_CIBLE)
    if etat != "idle" and joueurs[cible].get("active_source") != cible:
        raise Refus(_CIBLE)
    if set(_identite(joueurs[origine]).values()).intersection(_identite(joueurs[cible]).values()):
        raise Refus("Les deux pièces correspondent au même appareil.")
    for identifiant, autre in joueurs.items():
        if identifiant not in (origine, cible) and any(
                autre.get(k) in (origine, cible) for k in ("synced_to", "active_source", "active_group")):
            raise Refus("Dégroupez les lecteurs avant le transfert.")
    return etat


def _file(service, lecteur):
    file = service("player_queues/get", queue_id=lecteur)
    if (not isinstance(file, dict) or file.get("queue_id") != lecteur
            or file.get("available") is not True or type(file.get("items")) is not int):
        raise Refus("Vérifiez les files des deux lecteurs dans Music Assistant.")
    return file


def _piste(item, lecteur, qobuz):
    if (not isinstance(item, dict) or item.get("queue_id") != lecteur
            or not _valide(item.get("queue_item_id")) or not _titre_qobuz(item, qobuz)):
        raise Refus(_CONTENU)
    return item["queue_item_id"]


def _destination(service, lecteur, etat):
    """Comparer les repères de la file remplacée, sans arrêter ni vider le lecteur."""
    file = _file(service, lecteur)
    nombre, index = file["items"], file.get("current_index")
    if (file.get("state") != etat or nombre < 0 or file.get("overlay_enabled")
            or file.get("is_dynamic") or (etat == "playing" and file.get("active") is not True)):
        raise Refus(_CIBLE)
    if index is not None and (type(index) is not int or not 0 <= index < max(1, nombre)):
        raise Refus(_CIBLE)

    def repere(champ):
        piste = file.get(champ)
        if piste is None:
            return None
        if (not nombre or not isinstance(piste, dict) or piste.get("queue_id") != lecteur
                or not _valide(piste.get("queue_item_id"))):
            raise Refus(_CIBLE)
        return piste["queue_item_id"]

    courant = repere("current_item")
    if etat != "idle" and (courant is None or index is None):
        raise Refus(_CIBLE)
    # Le temps écoulé d'un titre en lecture varie normalement entre les deux appels.
    return etat, nombre, index, courant, repere("next_item"), file.get("active")


def _lecture(service, lecteur, qobuz):
    file = _file(service, lecteur)
    index = file.get("current_index")
    if (file.get("active") is not True or file.get("state") != "playing" or file.get("ended")
            or type(index) is not int or not 0 <= index < file["items"]):
        raise Refus(_SOURCE)
    if file.get("is_dynamic") or file.get("overlay_enabled"):
        raise Refus(_CONTENU)
    return file["items"], index, _piste(file.get("current_item"), lecteur, qobuz)


def transferer(service, profil, source, destination):
    """Un seul transfert natif MA, sans arrêt séparé ni nouvelle lecture en cas d’erreur."""
    if not isinstance(source, str) or not isinstance(destination, str) or source == destination:
        raise Refus("Choisissez deux pièces distinctes du foyer.")
    pieces = _affectations(profil)
    depart = _cible(profil, source, pieces)
    arrivee = _cible(profil, destination, pieces)
    origine, cible = depart[1], arrivee[1]
    qobuz = profil.get("qobuz")
    if not isinstance(qobuz, str) or not re.fullmatch(r"qobuz--[a-zA-Z0-9_-]+", qobuz):
        raise Refus(_CONTENU)
    etat_cible = _lecteurs(service, profil, depart, arrivee)
    precedente = _destination(service, cible, etat_cible)
    lecture = _lecture(service, origine, qobuz)
    nombre, index, courant = lecture
    # MA déplace la file intégrale, y compris les titres déjà joués.
    for debut in range(0, nombre, 50):
        taille = min(50, nombre - debut)
        lot = service("player_queues/items", queue_id=origine, offset=debut, limit=taille)
        if not isinstance(lot, list) or len(lot) != taille:
            raise Refus(_CONTENU)
        for i, item in enumerate(lot, debut):
            identifiant = _piste(item, origine, qobuz)
            if i == index and identifiant != courant:
                raise Refus("La file a changé. Vérifiez le titre en cours.")
    # Revérifier les deux appareils après la lecture des pages, juste avant le seul ordre.
    if _lecture(service, origine, qobuz) != lecture:
        raise Refus("La file a changé. Vérifiez le titre en cours.")
    if (_destination(service, cible, etat_cible) != precedente
            or _lecteurs(service, profil, depart, arrivee) != etat_cible):
        raise Refus(_CHANGEMENT)
    try:
        # Le transfert natif remplace l'ancienne file. Un vidage préalable serait
        # irréversible même si la lecture de départ venait de s'arrêter.
        # Sans auto_play forcé, MA ne relance pas une source passée en pause entre-temps.
        service("player_queues/transfer", source_queue_id=origine, target_queue_id=cible)
    except (ErreurPC, OSError):
        raise Refus("Transfert non confirmé. Vérifiez les deux pièces avant de réessayer.") from None
    return f"Transfert demandé de {source} vers {destination}."
