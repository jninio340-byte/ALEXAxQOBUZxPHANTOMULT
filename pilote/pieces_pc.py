"""Associer explicitement des lecteurs Music Assistant à ce foyer Windows.

L’appelant a vérifié l’identité du serveur avant d’employer son jeton. L’interface
ne reçoit pas les identifiants des lecteurs et ne choisit jamais la cible d’un
ordre à la place du profil local.
"""
import hashlib
import json
import re

from connexion_pc import ErreurPC
from controle_pc import commande_lecteur, uri_qobuz, verifier_destination, verifier_routage
from lambda_function import NAMES, Refus, ZONES
from sendspin_pc import verifier_sortie


_RESEAU = {"airplay": "AirPlay", "chromecast": "Google Cast", "dlna": "DLNA",
           "sonos": "Sonos", "sonos_s1": "Sonos S1"}
_IDENTIFIANTS = ("mac_address", "uuid", "cast_uuid", "airplay_id", "serial_number")
_LIEU = {"Salon": "au salon", "Cuisine": "dans la cuisine"}


def _valide(texte):
    return isinstance(texte, str) and 0 < len(texte) <= 512 and texte.isprintable() and texte.strip() != ""


def _domaine(joueur):
    fournisseur = joueur.get("provider")
    return fournisseur.partition("--")[0] if _valide(fournisseur) else ""


def _identite(joueur):
    appareil = joueur.get("device_info")
    ids = appareil.get("identifiers") if isinstance(appareil, dict) else None
    if not isinstance(ids, dict):
        return {}
    return {k: ids[k].strip().casefold() for k in _IDENTIFIANTS if _valide(ids.get(k))}


def _cle(profil, joueur):
    # Un changement de nom ou d’IP ne déplace pas une affectation vers une autre enceinte.
    valeurs = [profil["serveur"], joueur["player_id"], joueur["provider"], _identite(joueur)]
    return hashlib.sha256(json.dumps(valeurs, sort_keys=True).encode()).hexdigest()


def _volume(joueur):
    valeur = joueur.get("volume_level")
    return valeur if type(valeur) is int and 0 <= valeur <= 100 else -1


def _verifier_reseau(joueur, lecteur):
    if (not isinstance(joueur, dict) or joueur.get("player_id") != lecteur
            or joueur.get("type") != "player" or joueur.get("private")
            or _domaine(joueur) not in _RESEAU):
        raise Refus("Choisissez une enceinte réseau individuelle compatible.")
    if joueur.get("available") is not True or joueur.get("enabled") is not True:
        raise Refus("Allumez et activez cette enceinte dans Music Assistant.")
    if joueur.get("needs_setup"):
        raise Refus("Terminez l’appairage dans Music Assistant.")
    if not _identite(joueur):
        raise Refus("Music Assistant ne fournit pas d’identité stable pour cette enceinte.")
    verifier_routage(joueur, lecteur)
    # Une sortie secondaire n’est permise que si MA la rattache à cette enceinte.
    protocoles = joueur.get("output_protocols") or []
    if not isinstance(protocoles, list):
        raise Refus("Vérifiez les sorties de cette enceinte dans Music Assistant.")
    sorties = {p["output_protocol_id"] for p in protocoles if isinstance(p, dict)
               and _valide(p.get("output_protocol_id")) and p.get("available") is True
               and _valide(p.get("protocol_domain")) and p["protocol_domain"] in _RESEAU}
    actif = joueur.get("active_output_protocol")
    if ((protocoles and not sorties) or
            (actif not in (None, "native") and (not _valide(actif) or actif not in sorties))):
        raise Refus("Vérifiez le protocole de sortie de cette enceinte dans Music Assistant.")
    controle = joueur.get("volume_control")
    if not _valide(controle) or (controle != "native" and controle not in sorties):
        raise Refus("Choisissez un contrôle de volume réel sur cette enceinte.")


def _pc(profil):
    natif = profil.get("natif")
    if not isinstance(natif, dict) or not all(_valide(natif.get(k)) for k in ("lecteur", "client")):
        raise Refus("Associez d’abord la sortie audio de ce PC.")
    return natif


def _lire_pc(profil, joueur):
    natif = _pc(profil)
    verifier_sortie(natif)
    verifier_destination(joueur, natif["lecteur"], natif["client"])


def _fiche_pc(profil, joueurs):
    fiche = dict(cle="pc", nom="Ce PC", protocole="Sendspin", disponible=False, maximum=5,
                 raison="", volume=-1)
    try:
        natif = _pc(profil)
        joueur = next((p for p in joueurs if p.get("player_id") == natif["lecteur"]), None)
        if not joueur or not joueur.get("available"):
            # Le processus Sendspin s’arrête avec le relais. On doit pouvoir modifier
            # l’affectation à l’arrêt sans élargir les droits lors d’une commande.
            fiche["raison"] = "Associé, en attente du démarrage du lecteur."
        else:
            _lire_pc(profil, joueur)
            fiche["volume"] = _volume(joueur)
        fiche["disponible"] = True
    except (Refus, ErreurPC) as exc:
        fiche["raison"] = str(exc)
    return fiche


def _catalogue(service, profil):
    joueurs = service("players/all", return_disabled=True, return_unavailable=True)
    if not isinstance(joueurs, list):
        raise Refus("Liste des lecteurs Music Assistant indisponible.")
    joueurs = [p for p in joueurs if isinstance(p, dict) and _valide(p.get("player_id"))]
    fiches = [_fiche_pc(profil, joueurs)]
    appareils = {}
    for joueur in joueurs:
        domaine = _domaine(joueur)
        if domaine not in _RESEAU or joueur.get("private"):
            continue
        nom = joueur.get("display_name") or joueur.get("name")
        raison = ""
        try:
            _verifier_reseau(joueur, joueur["player_id"])
            if _volume(joueur) == -1:
                raise Refus("Vérifiez le volume de l’enceinte dans Music Assistant.")
        except Refus as erreur:
            raison = str(erreur)
        cle = _cle(profil, joueur)
        appareils[cle] = joueur
        fiches.append(dict(cle=cle, nom=nom.strip()[:100] if _valide(nom) else "Enceinte réseau",
                           protocole=_RESEAU[domaine], disponible=not raison, raison=raison,
                           maximum=15, volume=_volume(joueur)))
    return fiches, appareils


def _valider(choix):
    if not isinstance(choix, list) or not 1 <= len(choix) <= len(ZONES):
        raise Refus("Associez le salon et, si nécessaire, la cuisine.")
    pieces = {}
    for entree in choix:
        if not isinstance(entree, dict):
            raise Refus("Vérifiez les pièces du foyer.")
        zone, cle, plafond = entree.get("zone"), entree.get("cle"), entree.get("plafond", 5)
        if not isinstance(zone, str) or zone not in ZONES or zone in pieces:
            raise Refus("Choisissez chaque pièce une seule fois.")
        if not isinstance(cle, str) or not re.fullmatch("pc|[0-9a-f]{64}", cle):
            raise Refus("Sélectionnez une enceinte détectée dans ce foyer.")
        if any(cle == p["cle"] for p in pieces.values()):
            raise Refus("Choisissez des lecteurs différents pour les deux pièces.")
        maximum = 5 if cle == "pc" else 15
        if type(plafond) is not int or not 1 <= plafond <= maximum:
            raise Refus(f"Choisissez un plafond de 1 à {maximum} pour cent.")
        pieces[zone] = dict(cle=cle, plafond=plafond)
    if "Salon" not in pieces:
        raise Refus("Associez au moins le salon.")
    return pieces


def _affectations(profil):
    if "pieces" not in profil:
        return {"Salon": dict(cle="pc", nom="Ce PC", plafond=5)}
    pieces = profil["pieces"]
    if not isinstance(pieces, dict) or not all(isinstance(p, dict) and "plafond" in p for p in pieces.values()):
        raise Refus("Vérifiez les pièces du foyer.")
    _valider([dict(p, zone=z) for z, p in pieces.items()])
    for piece in pieces.values():
        if not _valide(piece.get("nom")) or (piece["cle"] != "pc" and not _valide(piece.get("lecteur"))):
            raise Refus("Vérifiez les associations des pièces.")
    return pieces


def resume_pieces(profil):
    pieces = _affectations(profil)
    return [dict(zone=zone, cle=pieces[zone]["cle"], nom=pieces[zone]["nom"],
                 plafond=pieces[zone]["plafond"]) for zone in ZONES if zone in pieces]


def inventaire(service, profil):
    fiches, _ = _catalogue(service, profil)
    return dict(enceintes=fiches, pieces=resume_pieces(profil))


def configurer_pieces(service, profil, pieces):
    """Recalculer les clés sur le serveur associé. Aucune valeur technique ne vient de l’UI."""
    resultat = _valider(pieces)
    fiches, appareils = _catalogue(service, profil)
    identites = set()
    for piece in resultat.values():
        cle = piece["cle"]
        choix = [f for f in fiches if f["cle"] == cle]
        if len(choix) != 1 or not choix[0]["disponible"]:
            raise Refus("Un lecteur a changé ou n’est plus disponible. Relancez la détection.")
        piece["nom"] = choix[0]["nom"]
        if cle == "pc":
            piece["lecteur"] = _pc(profil)["lecteur"]
        else:
            joueur = appareils[cle]
            piece["lecteur"] = joueur["player_id"]
            ids = set(_identite(joueur).values())
            if not ids.isdisjoint(identites):
                raise Refus("Ces deux noms désignent la même enceinte. Choisissez deux appareils distincts.")
            identites.update(ids)
    if len({piece["lecteur"] for piece in resultat.values()}) != len(resultat):
        raise Refus("Un lecteur ne peut pas desservir les deux pièces.")
    return dict(profil, pieces=resultat)


def _cible(profil, zone):
    piece = _affectations(profil).get(zone)
    if not piece:
        raise Refus("Cette pièce n’est pas associée dans Studio Maison.")
    if piece["cle"] == "pc":
        if "pieces" not in profil and not profil.get("natif") and _valide(profil.get("lecteur")):
            return piece, profil["lecteur"]
        return piece, _pc(profil)["lecteur"]
    return piece, piece["lecteur"]


def destination(service, profil, zone):
    piece, lecteur = _cible(profil, zone)
    joueur = service("players/get", player_id=lecteur)
    if piece["cle"] == "pc":
        if "pieces" not in profil and not profil.get("natif"):
            verifier_destination(joueur, lecteur)
        else:
            _lire_pc(profil, joueur)
    else:
        _verifier_reseau(joueur, lecteur)
        if _cle(profil, joueur) != piece["cle"]:
            raise Refus("L’identité de l’enceinte a changé. Vérifiez son affectation.")
    return joueur


def _titre_qobuz(item, source):
    """Un titre de bibliothèque et sa piste Qobuz ont deux identifiants distincts."""
    piste = item.get("media_item")
    flux = item.get("streamdetails")
    if not isinstance(piste, dict) or item.get("available", True) is not True:
        return False
    if flux is not None and (not isinstance(flux, dict) or flux.get("provider") != source
                             or flux.get("media_type", "track") != "track"):
        return False
    if piste.get("provider") != "library":
        return bool(uri_qobuz(piste, source, "track") and
                    (flux is None or flux.get("item_id", piste["item_id"]) == piste["item_id"]))

    identifiant = piste.get("item_id")
    mappings = piste.get("provider_mappings")
    if (piste.get("media_type") != "track" or piste.get("is_playable", True) is not True
            or not _valide(identifiant) or piste.get("uri") != f"library://track/{identifiant}"
            or not isinstance(mappings, list) or not all(isinstance(m, dict) for m in mappings)):
        return False

    # Pour un titre préchargé, MA indique le flux choisi. En son absence, une
    # seule correspondance disponible est recevable, sans autre source possible.
    candidats = [m for m in mappings if m.get("available", True) is not False]
    if flux is not None:
        candidats = [m for m in candidats if m.get("provider_instance") == source
                     and m.get("item_id") == flux.get("item_id")]
    if len(candidats) != 1:
        return False
    mapping = candidats[0]
    return bool(mapping.get("provider_instance") == source and mapping.get("provider_domain") == "qobuz"
                and mapping.get("available", True) is True and _valide(mapping.get("item_id"))
                and re.fullmatch(r"[a-zA-Z0-9_-]+", mapping["item_id"]))


def _verifier_file(service, lecteur, source, action):
    """Ne pas reprendre une file étrangère déjà présente sur une enceinte du réseau."""
    file = service("player_queues/get", queue_id=lecteur)
    if not isinstance(file, dict) or file.get("queue_id") != lecteur:
        raise Refus("Vérifiez la file de lecture de cette enceinte.")
    controles = [file.get("current_item")]
    if action == "Suivant":
        controles.append(file.get("next_item"))
    if action == "Precedent":
        index = file.get("current_index")
        if type(index) is not int or index < 1:
            raise Refus("Aucun titre précédent à vérifier.")
        precedent = service("player_queues/items", queue_id=lecteur, offset=index - 1, limit=1)
        if not isinstance(precedent, list) or len(precedent) != 1:
            raise Refus("Impossible de vérifier le titre précédent.")
        controles.extend(precedent)
    for item in controles:
        if not isinstance(item, dict) or item.get("queue_id") != lecteur or not _titre_qobuz(item, source):
            raise Refus("Choisissez un titre Qobuz disponible sur cette enceinte.")


def commande_piece(service, profil, intention, selection=None):
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES:
        raise Refus("Commande musicale inconnue.")
    action, zone = NAMES[nom]
    if action == "Transferer":
        raise Refus("Les transferts entre pièces sont désactivés dans Studio Maison.")
    piece, lecteur = _cible(profil, zone)

    def lire():
        if piece["cle"] != "pc" and action in ("Reprendre", "Suivant", "Precedent"):
            _verifier_file(service, lecteur, profil["qobuz"], action)
        return destination(service, profil, zone)

    return commande_lecteur(service, lecteur, profil["qobuz"], intention, piece["plafond"],
                            lire=lire, lieu=_LIEU[zone], selection=selection)
