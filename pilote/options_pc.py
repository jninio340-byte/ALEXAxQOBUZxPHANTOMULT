"""Options Qobuz d’une seule pièce, sur le serveur du foyer déjà identifié."""
import re
import time

from controle_pc import _rechercher, _verifier_lecteur
from lambda_function import Refus
from pieces_pc import _cible, _titre_qobuz, destination
from sendspin_pc import verifier_sortie


_ALEATOIRE = {"Aleatoire": True, "Ordre": False}
_REPETITION = {"RepeterTitre": "one", "RepeterFile": "all", "FinRepetition": "off"}
OPTIONS = frozenset((*_ALEATOIRE, *_REPETITION, "Info", "Favori", "Ajouter", "Muet", "Son"))
_FILE = "Vérifiez la file Qobuz de cette pièce dans Music Assistant."


def _file(service, lecteur):
    file = service("player_queues/get", queue_id=lecteur)
    if (not isinstance(file, dict) or file.get("queue_id") != lecteur
            or file.get("available", True) is not True):
        raise Refus(_FILE)
    return file


def _courant(file, joueur, source):
    """Un ancien titre conservé à l’arrêt ne doit pas être annoncé ou mis en favori."""
    item = file.get("current_item")
    media = joueur.get("current_media") or {}
    if (file.get("state") not in ("playing", "paused") or file.get("active") is not True
            or file["state"] != joueur.get("playback_state")
            or not isinstance(item, dict) or item.get("queue_id") != file["queue_id"]
            or not isinstance(media, dict)
            or media.get("queue_item_id") not in (None, item.get("queue_item_id"))
            or not _titre_qobuz(item, source)):
        raise Refus("Aucun titre Qobuz en cours ou en pause dans cette pièce.")
    return item["media_item"]


def _nom(piste):
    def texte(s):
        return " ".join(s.split())[:120] if isinstance(s, str) else ""

    titre = texte(piste.get("name"))
    if not titre:
        raise Refus("Le titre en cours ne comporte pas de nom.")
    artistes = [texte(artiste.get("name")) for artiste in piste.get("artists") or []
                if isinstance(artiste, dict)]
    auteur = ", ".join(filter(None, artistes))[:120]
    return titre + (" par " + auteur if auteur else "")


def _favori(service, piste, source):
    # MA peut répercuter un favori sur les sources configurées. Refuser les
    # correspondances multiples, y compris si un autre fournisseur est hors ligne.
    liens = piste["provider_mappings"]
    if (len(liens) != 1 or liens[0].get("provider_instance") != source
            or liens[0].get("provider_domain") != "qobuz"):
        raise Refus("Ce titre ne correspond pas à une source Qobuz unique.")
    if piste.get("favorite") is True:
        return "Ce titre est déjà dans les favoris de Music Assistant."
    # _titre_qobuz a vérifié la correspondance, y compris pour un titre de bibliothèque.
    uri = f"{source}://track/{liens[0]['item_id']}"
    service("music/favorites/add_item", item=uri)
    return "Titre ajouté aux favoris de Music Assistant."


def _verifier_contenu(service, file, source):
    """Un changement d’ordre ou de boucle peut rendre une autre piste audible."""
    nombre = file.get("items")
    if type(nombre) is not int or nombre < 1:
        raise Refus("Ajoutez d’abord un titre Qobuz dans la file de cette pièce.")
    lecteur = file["queue_id"]
    for debut in range(0, nombre, 40):
        limite = min(40, nombre - debut)
        titres = service("player_queues/items", queue_id=lecteur, offset=debut, limit=limite)
        if (not isinstance(titres, list) or len(titres) != limite
                or any(not isinstance(i, dict) or i.get("queue_id") != lecteur
                       or not _titre_qobuz(i, source) for i in titres)):
            raise Refus("Vérifiez que tous les titres de la file viennent de la source Qobuz associée.")


def _son_confirme(profil, joueur, muet):
    if joueur.get("volume_muted") is not muet:
        return False
    natif = profil.get("natif")
    if not natif or natif.get("lecteur") != joueur["player_id"]:
        return True
    statut = verifier_sortie(natif)
    return (statut.get("player_muted") == str(int(muet))
            and (muet or statut.get("player_volume") == str(joueur.get("volume_level"))))


def _sourdine(service, profil, zone, joueur, plafond, muet):
    lecteur = joueur["player_id"]
    # Le mode « fake » de MA peut restaurer un ancien volume inconnu. Ne
    # jamais le démuter, ni envoyer d’ordre à un contrôle externe.
    native = joueur.get("mute_control") == "native"
    if not native:
        if not muet:
            raise Refus("Cette sortie ne gère pas la sourdine native. Demandez un volume précis.")
        if joueur.get("volume_control") != "native":
            raise Refus("Le contrôle de sourdine de cette enceinte est indisponible.")
        service("players/cmd/volume_set", player_id=lecteur, volume_level=0)
    else:
        if not muet:
            niveau = _verifier_lecteur(joueur, "Son", plafond)
            if niveau == 0:
                raise Refus("Le volume est à zéro. Demandez un volume précis avant de rétablir le son.")
            if type(joueur.get("volume_muted")) is not bool:
                raise Refus("Impossible de confirmer la sourdine de ce lecteur.")
            if profil.get("natif") and profil["natif"].get("lecteur") == lecteur:
                statut = verifier_sortie(profil["natif"])
                if (statut.get("player_volume") != str(niveau)
                        or statut.get("player_muted") != str(int(joueur["volume_muted"]))):
                    raise Refus("Vérifiez le volume et la sourdine du lecteur autonome.")
        if _son_confirme(profil, joueur, muet):
            return "Le son est déjà coupé." if muet else "Le son est déjà activé."
        service("players/cmd/volume_mute", player_id=lecteur, muted=muet)
    # Les lecteurs mettent parfois à jour leur état avec un léger retard.
    # Une seule écriture, puis uniquement des contrôles de la même destination.
    for delai in (0, 0.1, 0.2):
        if delai:
            time.sleep(delai)
        etat = destination(service, profil, zone)
        if native and _son_confirme(profil, etat, muet):
            return "Son coupé." if muet else "Sourdine désactivée."
        if not native and etat.get("volume_level") == 0:
            return "Volume à zéro. Pour rétablir le son, demandez un volume précis."
    raise Refus("Commande envoyée. Vérifiez la sourdine sur le lecteur.")


def option_pc(service, profil, zone, action, valeur="", selection=None):
    """Exécuter une option après vérification de la pièce et de sa propre file."""
    if (not isinstance(action, str) or action not in OPTIONS or not isinstance(zone, str)
            or not isinstance(profil.get("qobuz"), str)
            or not re.fullmatch(r"qobuz--[a-zA-Z0-9_-]+", profil["qobuz"])):
        raise Refus("Vérifiez la commande, la pièce et la source Qobuz.")
    if selection is not None and (action != "Ajouter" or not isinstance(selection, str)
                                  or not re.fullmatch("[a-f0-9]{64}", selection)):
        raise Refus("Sélectionnez un titre Qobuz.")
    piece, lecteur = _cible(profil, zone)
    source, plafond = profil["qobuz"], piece["plafond"]
    joueur = destination(service, profil, zone)
    if action == "Muet":
        return _sourdine(service, profil, zone, joueur, plafond, True)
    if action == "Ajouter":
        _verifier_lecteur(joueur, action, plafond)
        uri = _rechercher(service, source, "track", valeur, selection)
    file = _file(service, lecteur)
    if action in ("Info", "Favori"):
        piste = _courant(file, joueur, source)
        if action == "Info":
            return _nom(piste) + (" est en pause." if file["state"] == "paused" else ".")
        return _favori(service, piste, source)
    if action == "Son":
        if joueur.get("playback_state") in ("playing", "paused"):
            _courant(file, joueur, source)
        return _sourdine(service, profil, zone, joueur, plafond, False)
    if file.get("is_dynamic"):
        raise Refus("Quittez le mode dynamique de Music Assistant avant de modifier cette file.")
    _verifier_lecteur(joueur, action, plafond)
    if action != "Ajouter" or type(file.get("items")) is not int or file.get("items") != 0:
        _verifier_contenu(service, file, source)
    # Ne pas utiliser un ancien contrôle du volume ou de l’identité après la recherche.
    _verifier_lecteur(destination(service, profil, zone), action, plafond)
    if action == "Ajouter":
        service("player_queues/play_media", queue_id=lecteur, media=uri, option="add")
        return "Titre Qobuz ajouté à la file."
    if action in _ALEATOIRE:
        service("player_queues/shuffle", queue_id=lecteur, shuffle_enabled=_ALEATOIRE[action])
        return "Lecture aléatoire activée." if _ALEATOIRE[action] else "Lecture dans l’ordre."
    service("player_queues/repeat", queue_id=lecteur, repeat_mode=_REPETITION[action])
    return {"RepeterTitre": "Répétition du titre activée.", "RepeterFile": "Répétition de la file activée.",
            "FinRepetition": "Répétition désactivée."}[action]
