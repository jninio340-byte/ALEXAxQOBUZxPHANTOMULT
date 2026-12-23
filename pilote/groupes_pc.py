"""File commune d’un groupe permanent Music Assistant explicitement sélectionné.

Le serveur a été identifié par l’appelant. Aucune création de groupe, modification
de ses membres ni commande de volume collectif ne passe par ce module.
"""
from connexion_pc import ErreurPC
from controle_pc import commande_lecteur
from lambda_function import NAMES, Refus, VOLUME
from pieces_pc import (_affectations, _cible, _domaine, _identite, _maximum, _valide,
                       _verifier_file, _volume, verifier_joueur)


_GROUPES = {"universal_group", "sync_group"}
_CONFIG = ("Dans Music Assistant, créez un seul lecteur de groupe à membres fixes "
           "avec exactement les pièces sélectionnées.")
_LIENS = "Vérifiez les membres du groupe et déconnectez tout autre groupement."


def _selection(profil, zones):
    if (not isinstance(zones, list) or len(zones) < 2 or not all(isinstance(z, str) for z in zones)
            or len(set(zones)) != len(zones)):
        raise Refus("Choisissez au moins deux pièces distinctes pour la file commune.")
    affectations = _affectations(profil)
    resultat = {}
    for zone in zones:
        piece, lecteur = _cible(profil, zone, affectations)
        if lecteur in resultat:
            raise Refus("Le même lecteur ne peut pas représenter deux pièces.")
        resultat[lecteur] = (zone, piece)
    return resultat


def _correspond(liste, attendus):
    return (isinstance(liste, list) and len(liste) == len(attendus)
            and all(_valide(nom) for nom in liste) and set(liste) == set(attendus))


def _groupe(service, lecteurs, membres):
    candidats = [p for p in lecteurs.values() if p.get("type") == "group"
                 and _domaine(p) in _GROUPES and _correspond(p.get("static_group_members"), membres)]
    if len(candidats) != 1:
        raise Refus(_CONFIG)
    groupe = candidats[0]
    gid = groupe["player_id"]
    fonctions = groupe.get("supported_features")
    if (gid in membres or groupe.get("available") is not True or groupe.get("enabled") is not True
            or groupe.get("private") or groupe.get("needs_setup")
            or not isinstance(fonctions, list) or "set_members" in fonctions
            or groupe.get("synced_to") or groupe.get("active_group")
            or groupe.get("active_source") not in (None, gid)
            or not _correspond(groupe.get("group_members"), membres)):
        raise Refus(_LIENS)
    # MA 2.11 peut exposer le préréglage d’un groupe universel dynamique dans
    # static_group_members. Vérifier également ses deux paramètres persistants.
    try:
        dynamique = service("config/players/get_value", player_id=gid, key="dynamic_members")
        configures = service("config/players/get_value", player_id=gid, key="group_members")
    except ErreurPC:
        raise Refus("Autorisez la lecture des réglages des lecteurs de Music Assistant.") from None
    if dynamique is not False or not _correspond(configures, membres):
        raise Refus(_CONFIG)
    return groupe


def _routage(joueur, groupe, membres, lecteurs):
    """Seuls les liens internes au groupe sélectionné sont admissibles."""
    identifiant, gid = joueur["player_id"], groupe["player_id"]
    actif, maitre = joueur.get("active_group"), joueur.get("synced_to")
    enfants = joueur.get("group_members")
    if (actif not in (None, gid) or joueur.get("static_group_members") not in ([], [identifiant])
            or not isinstance(enfants, list)):
        raise Refus(_LIENS)
    if actif is None:
        if (maitre or enfants not in ([], [identifiant])
                or joueur.get("active_source") not in (None, identifiant)):
            raise Refus(_LIENS)
    else:
        if joueur.get("active_source") not in (None, gid):
            raise Refus(_LIENS)
        # Un groupe synchronisé désigne l’un de ses membres comme maître.
        # Les relations doivent être réciproques et ne désigner aucune autre sortie.
        if maitre is not None or enfants not in ([], [identifiant]):
            if _domaine(groupe) != "sync_group":
                raise Refus(_LIENS)
            if maitre is not None:
                if (not _valide(maitre) or maitre == identifiant or maitre not in membres or enfants
                        or not _correspond(lecteurs[maitre].get("group_members"), membres)):
                    raise Refus(_LIENS)
            elif (not _correspond(enfants, membres) or
                  any(lecteurs[k].get("synced_to") != identifiant for k in membres if k != identifiant)):
                raise Refus(_LIENS)
    # Une fois tous les liens vérifiés, appliquer les mêmes contrôles physiques
    # et de protocole qu’à une sortie isolée, sans toucher à l’état reçu de MA.
    return dict(joueur, active_group=None, active_source=identifiant, synced_to=None, group_members=[])


def _lire(service, profil, membres, action=None):
    liste = service("players/all", return_disabled=True, return_unavailable=True)
    if not isinstance(liste, list):
        raise Refus("Liste des lecteurs Music Assistant indisponible.")
    lecteurs = {p["player_id"]: p for p in liste if isinstance(p, dict) and _valide(p.get("player_id"))}
    if len(lecteurs) != len(liste) or not membres.keys() <= lecteurs.keys():
        raise Refus("Un des lecteurs sélectionnés est absent ou ambigu.")
    groupe = _groupe(service, lecteurs, membres)
    gid = groupe["player_id"]
    for identifiant, autre in lecteurs.items():
        if identifiant == gid or identifiant in membres:
            continue
        rattache = autre.get("synced_to")
        if (autre.get("active_group") == gid or autre.get("active_source") == gid
                or (rattache is not None and (not _valide(rattache) or rattache in membres))):
            raise Refus(_LIENS)
    niveaux = []
    identites = set()
    for lecteur, (zone, piece) in membres.items():
        joueur = _routage(lecteurs[lecteur], groupe, membres, lecteurs)
        verifier_joueur(profil, piece, lecteur, joueur)
        ids = set(_identite(joueur).values())
        if not identites.isdisjoint(ids):
            raise Refus("Deux pièces correspondent au même appareil.")
        identites.update(ids)
        niveau = _volume(joueur)
        if action and action not in ("Arreter", "Pause"):
            if joueur.get("powered") is False:
                raise Refus(f"Allumez le lecteur de la pièce {zone} avant de lancer le groupe.")
            if not 0 <= niveau <= piece["plafond"]:
                raise Refus(f"Vérifiez le volume de la pièce {zone} et son plafond de {piece['plafond']} %.")
        niveaux.append(niveau)
    # Le niveau du lecteur virtuel peut être nul. Afficher le maximum réel et
    # ne jamais s’en servir pour remplacer le contrôle individuel ci-dessus.
    return dict(groupe, volume_level=max(niveaux) if min(niveaux) >= 0 else None,
                plafond=max(p["plafond"] for _, p in membres.values()))


def etat_groupe(service, profil, zones):
    """Renvoyer le lecteur virtuel vérifié pour afficher sa file, même au repos."""
    return _lire(service, profil, _selection(profil, zones))


def commande_groupe(service, profil, intention, zones, selection=None):
    """Envoyer une seule commande au groupe fixe vérifié, sans solution de repli."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str) or nom not in NAMES:
        raise Refus("Commande musicale inconnue.")
    action = NAMES[nom][0]
    if action in VOLUME or action == "Transferer":
        raise Refus("Le volume collectif et le transfert ne sont pas disponibles en file commune.")
    membres = _selection(profil, zones)
    initial = _lire(service, profil, membres, action)
    gid = initial["player_id"]
    fournisseur = initial["provider"]
    plafond = initial["plafond"]
    if action in ("Reprendre", "Suivant", "Precedent"):
        _verifier_file(service, gid, profil["qobuz"], action)
        initial = None  # relire la composition après la vérification de la file

    def lire():
        nonlocal initial
        if initial is not None:
            courant, initial = initial, None
            return courant
        courant = _lire(service, profil, membres, action)
        if courant["player_id"] != gid or courant["provider"] != fournisseur:
            raise Refus("Le groupe a changé. Vérifiez la sélection.")
        return courant

    return commande_lecteur(service, gid, profil["qobuz"], intention, plafond,
                            lire=lire, lieu=f"sur la file commune de {len(zones)} pièces",
                            selection=selection, maximum=max(_maximum(profil, p["cle"]) for _, p in membres.values()))
