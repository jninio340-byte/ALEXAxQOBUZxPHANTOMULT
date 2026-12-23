"""Associer explicitement des lecteurs Music Assistant à ce foyer Windows.

L’appelant a vérifié l’identité du serveur avant d’employer son jeton. L’interface
ne reçoit pas les identifiants des lecteurs et ne choisit jamais la cible d’un
ordre à la place du profil local.
"""
import hashlib
import json
import re
import unicodedata

from connexion_pc import ErreurPC
from controle_pc import Cible, commande_lecteurs, uri_qobuz, verifier_destination, verifier_routage
from lambda_function import NAMES, Refus, VOLUME
from sendspin_pc import verifier_sortie


_RESEAU = {"airplay": "AirPlay", "chromecast": "Google Cast", "dlna": "DLNA",
           "sonos": "Sonos", "sonos_s1": "Sonos S1"}
_IDENTIFIANTS = ("mac_address", "uuid", "cast_uuid", "airplay_id", "serial_number")
_LIEU = {"Salon": "au salon", "Cuisine": "dans la cuisine"}
_PONCTUATION = str.maketrans("’‘ʼ‐‑–—", "'''----")


def nom_piece(valeur):
    """Conserver un nom lisible, sans caractères de contrôle ni balises vocales."""
    if not isinstance(valeur, str) or not valeur.isprintable():
        raise Refus("Indiquez un nom de pièce.")
    texte = " ".join(unicodedata.normalize("NFC", valeur).translate(_PONCTUATION).split())
    if (not 1 <= len(texte) <= 48 or not re.fullmatch(r"[^\W_]+(?:[ '-][^\W_]+)*", texte)
            or not any(c.isalpha() for c in texte)
            or any(c not in "0123456789 '-" and not unicodedata.name(c, "").startswith("LATIN ")
                   for c in texte)):
        raise Refus("Nommez chaque pièce en 1 à 48 caractères avec des lettres latines, "
                    "des chiffres, des espaces, des apostrophes ou des tirets.")
    return texte


def cle_nom(valeur):
    """Détecter aussi les doublons qui diffèrent seulement par l’orthographe."""
    texte = nom_piece(valeur).casefold().replace("œ", "oe").replace("æ", "ae")
    texte = unicodedata.normalize("NFD", texte.replace("-", " ").replace("'", " "))
    return "".join(c for c in texte if not unicodedata.combining(c))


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
        fiche["maximum"] = _maximum(profil, "pc")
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


def _maximum(profil, cle):
    # Les clés autorisées viennent du profil local, jamais d'une commande.
    # Les lecteurs réseau sont identifiés par serveur et matériel, le PC par son appairage.
    sorties = profil.get("sorties_100")
    if (isinstance(sorties, list) and cle in sorties
            and all(isinstance(c, str) and re.fullmatch("pc|[0-9a-f]{64}", c) for c in sorties)
            and len(set(sorties)) == len(sorties)):
        if cle == "pc":
            _pc(profil)
        return 100
    if cle == "pc":
        return 5
    return 20 if profil.get("sortie_20") == cle else 15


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
                           maximum=_maximum(profil, cle), volume=_volume(joueur)))
    return fiches, appareils


def _valider(choix, profil):
    if not isinstance(choix, list):
        raise Refus("Vérifiez les pièces du foyer.")
    pieces = {}
    noms = set()
    cles = set()
    for entree in choix:
        if not isinstance(entree, dict):
            raise Refus("Vérifiez les pièces du foyer.")
        zone = nom_piece(entree.get("zone"))
        cle, plafond = entree.get("cle"), entree.get("plafond", 5)
        nom = cle_nom(zone)
        if nom in noms:
            raise Refus("Choisissez un nom différent pour chaque pièce.")
        if not isinstance(cle, str) or not re.fullmatch("pc|[0-9a-f]{64}", cle):
            raise Refus("Sélectionnez une enceinte détectée dans ce foyer.")
        if cle in cles:
            raise Refus("Choisissez des lecteurs différents pour chaque pièce.")
        maximum = _maximum(profil, cle)
        if type(plafond) is not int or not 1 <= plafond <= maximum:
            raise Refus(f"Choisissez un plafond de 1 à {maximum} pour cent.")
        pieces[zone] = dict(cle=cle, plafond=plafond)
        noms.add(nom)
        cles.add(cle)
    return pieces


def _affectations(profil):
    if "pieces" not in profil:
        if profil.get("natif") or profil.get("lecteur"):
            return {"Salon": dict(cle="pc", nom="Ce PC", plafond=5)}
        return {}
    pieces = profil["pieces"]
    if not isinstance(pieces, dict) or not all(isinstance(p, dict) and "plafond" in p for p in pieces.values()):
        raise Refus("Vérifiez les pièces du foyer.")
    if _valider([dict(p, zone=z) for z, p in pieces.items()], profil).keys() != pieces.keys():
        raise Refus("Vérifiez les noms enregistrés dans Pièces.")
    lecteurs = set()
    for piece in pieces.values():
        if not _valide(piece.get("nom")) or (piece["cle"] != "pc" and not _valide(piece.get("lecteur"))):
            raise Refus("Vérifiez les associations des pièces.")
        lecteur = _pc(profil)["lecteur"] if piece["cle"] == "pc" else piece["lecteur"]
        if lecteur in lecteurs:
            raise Refus("Un même lecteur est affecté à plusieurs pièces.")
        lecteurs.add(lecteur)
    return pieces


def resume_pieces(profil):
    pieces = _affectations(profil)
    return [dict(zone=zone, cle=piece["cle"], nom=piece["nom"], plafond=piece["plafond"])
            for zone, piece in pieces.items()]


def inventaire(service, profil):
    fiches, _ = _catalogue(service, profil)
    return dict(enceintes=fiches, pieces=resume_pieces(profil))


def configurer_pieces(service, profil, pieces):
    """Recalculer les clés sur le serveur associé. Aucune valeur technique ne vient de l’UI."""
    resultat = _valider(pieces, profil)
    if not resultat:
        # La suppression de la dernière pièce ne doit pas réactiver le salon historique.
        return dict(profil, pieces={})
    precedentes = _affectations(profil)
    fiches, appareils = _catalogue(service, profil)
    index = {}
    for fiche in fiches:
        cle = fiche["cle"]
        index[cle] = fiche if cle not in index else None
    identites = set()
    for zone, piece in resultat.items():
        cle = piece["cle"]
        choix = index.get(cle)
        avant = precedentes.get(zone)
        if not choix or not choix["disponible"]:
            # Une enceinte éteinte ne doit pas bloquer l’édition des autres pièces.
            # Geler son affectation, y compris le plafond. La revérifier à chaque ordre.
            if (not avant or avant["cle"] != cle or avant["plafond"] != piece["plafond"]
                    or (cle in index and not choix)):
                raise Refus("Un lecteur a changé ou n’est plus disponible. Relancez la détection.")
            piece.update(avant)
        else:
            piece["nom"] = choix["nom"]
        if cle == "pc":
            piece["lecteur"] = _pc(profil)["lecteur"]
            continue
        if cle in appareils:
            piece["lecteur"] = appareils[cle]["player_id"]
            # Conserver les liens entre protocoles même quand l’un d’eux disparaît.
            piece["empreintes"] = sorted(hashlib.sha256((profil["serveur"] + "\n" + valeur).encode()).hexdigest()
                                         for valeur in set(_identite(appareils[cle]).values()))
        ids = piece.get("empreintes", [])
        if not identites.isdisjoint(ids):
            raise Refus("Ces deux noms désignent la même enceinte. Choisissez deux appareils distincts.")
        identites.update(ids)
    if len({piece["lecteur"] for piece in resultat.values()}) != len(resultat):
        raise Refus("Un lecteur ne peut pas desservir plusieurs pièces.")
    return dict(profil, pieces=resultat)


def _cible(profil, zone, affectations=None):
    pieces = _affectations(profil) if affectations is None else affectations
    piece = pieces.get(zone)
    if not piece:
        raise Refus("Cette pièce n’est pas associée dans Studio Maison.")
    if piece["cle"] == "pc":
        if "pieces" not in profil and not profil.get("natif") and _valide(profil.get("lecteur")):
            return piece, profil["lecteur"]
        return piece, _pc(profil)["lecteur"]
    return piece, piece["lecteur"]


def destination(service, profil, zone):
    piece, lecteur = _cible(profil, zone)
    return _destination(service, profil, piece, lecteur)


def _destination(service, profil, piece, lecteur):
    joueur = service("players/get", player_id=lecteur)
    return verifier_joueur(profil, piece, lecteur, joueur)


def verifier_joueur(profil, piece, lecteur, joueur):
    """Vérifier l’identité d’un état reçu par lecture individuelle ou inventaire."""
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
    """Compatibilité des intentions historiques, sans interpréter une zone fournie en slot."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES:
        raise Refus("Commande musicale inconnue.")
    return commande_pieces(service, profil, intention, [NAMES[nom][1]], selection)


def commande_pieces(service, profil, intention, zones, selection=None):
    """Le pont local ou le modèle ASK contrôlé désigne des pièces, jamais des lecteurs."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES:
        raise Refus("Commande musicale inconnue.")
    action = NAMES[nom][0]
    if action == "Transferer":
        raise Refus("Les transferts entre pièces sont désactivés dans Studio Maison.")
    if (not isinstance(zones, list) or not zones or not all(isinstance(z, str) for z in zones)
            or len(set(zones)) != len(zones)):
        raise Refus("Sélectionnez une ou plusieurs pièces distinctes du foyer.")
    if len(zones) > 1 and action in VOLUME:
        raise Refus("Réglez le volume d’une seule pièce à la fois.")
    affectations = _affectations(profil)
    cibles = []
    for zone in zones:
        piece, lecteur = _cible(profil, zone, affectations)

        def lire(piece=piece, lecteur=lecteur):
            if piece["cle"] != "pc" and action in ("Reprendre", "Suivant", "Precedent"):
                _verifier_file(service, lecteur, profil["qobuz"], action)
            return _destination(service, profil, piece, lecteur)

        lieu = _LIEU.get(zone, f"dans la pièce {zone}")
        cibles.append(Cible(zone, lecteur, piece["plafond"], lire, lieu, _maximum(profil, piece["cle"])))
    return commande_lecteurs(service, profil["qobuz"], intention, cibles, selection)
