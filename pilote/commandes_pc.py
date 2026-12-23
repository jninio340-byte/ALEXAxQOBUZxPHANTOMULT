"""Exécution locale des commandes 1.3. Les identités audio viennent du profil Windows."""
import re
import unicodedata

from controle_pc import resultats_qobuz
from groupes_pc import commande_groupe
from interruption_pc import annuler as priorite_utilisateur
from lambda_function import MEDIA, NAMES, Refus
from memoire_pc import annuler, derniere_piece, memoriser, programmer
from modele_pieces import zones_actives
from options_pc import OPTIONS, option_pc
from pieces_pc import commande_pieces, resume_pieces
from transfert_pc import transferer


def modele_actuel(profil):
    preuve = profil.get("modele_alexa")
    return bool(isinstance(preuve, dict) and preuve.get("version") in ("1.3", "1.4")
                and preuve.get("skill") == profil.get("skill")
                and preuve.get("serveur") == profil.get("serveur")
                and profil.get("zones_alexa") and zones_actives(profil))


def option(service, profil, zone, operation, valeur="", selection=None):
    """Les actions particulières restent individuelles, y compris depuis le bureau."""
    zones = {p["zone"] for p in resume_pieces(profil)}
    if not isinstance(zone, str) or zone not in zones or not isinstance(operation, str):
        raise Refus("Choisissez une pièce associée.")
    if selection is not None and operation != "Ajouter":
        raise Refus("Sélection inattendue pour cette commande.")
    if operation in OPTIONS:
        priorite_utilisateur(profil, [zone], operation)
        return option_pc(service, profil, zone, operation, valeur, selection=selection)
    if operation == "Minuterie":
        if not isinstance(valeur, str) or not re.fullmatch(r"[0-9]{1,3}", valeur):
            raise Refus("Indiquez une durée de 1 à 180 minutes.")
        return programmer(profil, zone, int(valeur))
    if operation == "AnnulerMinuterie":
        return annuler(profil, zone)
    if operation == "Transferer" and isinstance(valeur, str) and valeur in zones:
        priorite_utilisateur(profil, [zone, valeur], operation)
        return transferer(service, profil, zone, valeur)
    raise Refus("Vérifiez la commande et la pièce de destination.")


def _texte(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.casefold()) if c.isalnum())


def _service_musique(service):
    """Partager les recherches de titre et d’artiste uniquement pendant cet ordre libre."""
    recherches = []

    def appel(commande, **params):
        limite = params.get("limit")
        if commande != "music/search" or type(limite) is not int or not 1 <= limite <= 8:
            return service(commande, **params)
        # Comparer tous les critères, dont l’instance, le genre et le texte.
        # resultats_qobuz borne à nouveau la liste et vérifie chaque URI.
        requete = dict(params, limit=8)
        for precedente, reponse in recherches:
            if requete == precedente:
                return reponse
        reponse = service(commande, **params)
        if limite == 8:
            recherches.append((params, reponse))
        return reponse

    return appel


def _musique(service, profil, valeur):
    # Des noms comme « Get Lucky » existent à la fois comme titre et comme artiste.
    # Une demande avec « du » ou « l'artiste » a déjà été classée comme Artiste.
    for action in ("Titre", "Artiste"):
        for cle, item in resultats_qobuz(service, profil["qobuz"], MEDIA[action], valeur):
            nom = item.get("name")
            if isinstance(nom, str) and _texte(nom) and _texte(nom) == _texte(valeur):
                return action, cle
    return "Titre", None


def _groupe_existant(service, profil, zones):
    # Utiliser la file commune si ces sorties forment déjà un groupe permanent.
    # Toute ambiguïté ou incohérence du groupe sera refusée par commande_groupe.
    membres = {profil["pieces"][z]["lecteur"] if profil["pieces"][z]["cle"] != "pc"
               else profil["natif"]["lecteur"] for z in zones}
    lecteurs = service("players/all", return_disabled=True, return_unavailable=True)
    if not isinstance(lecteurs, list):
        raise Refus("Vérifiez les lecteurs du foyer.")
    return any(isinstance(p, dict) and p.get("type") == "group"
               and isinstance(p.get("static_group_members"), list)
               and set(p["static_group_members"]) == membres for p in lecteurs)


def executer_voix(service, profil, demande):
    """Une pièce omise désigne la dernière pièce confirmée ou l’unique pièce vocale."""
    zones = zones_actives(profil)
    operation, zone = demande["action"], demande.get("zone")
    valeur = demande.get("valeur") or ""
    if not zones:
        raise Refus("Synchronisez d’abord les pièces avec Alexa.")
    if zone is None:
        zone = zones[0] if len(profil["zones_alexa"]) == 1 else derniere_piece(profil)
        if zone not in zones:
            raise Refus("Précisez le nom de la pièce.")
    partout = zone == "*"
    if partout:
        if (operation not in (*MEDIA, "Musique", "Pause", "Arreter") or len(zones) < 2
                or set(zones) != set(profil.get("zones_alexa", []))):
            raise Refus("Vérifiez les pièces à commander ensemble dans Commandes Alexa.")
    elif zone not in zones:
        raise Refus("Cette pièce n’est pas synchronisée avec Alexa.")
    selection = None
    if operation == "Musique":
        service = _service_musique(service)
        operation, selection = _musique(service, profil, valeur)
    if operation == "Transferer":
        cible = demande.get("destination")
        if cible not in zones:
            raise Refus("Précisez une pièce de destination synchronisée.")
        message = option(service, profil, zone, operation, cible)
        zone = cible
    elif operation + "Salon" in NAMES:
        priorite_utilisateur(profil, zones if partout else [zone], operation)
        # Le moteur a un nom d’opération historique. Seules les pièces choisies
        # localement déterminent les destinations réelles.
        intention = {"name": operation + "Salon"}
        if operation in MEDIA or operation == "Volume":
            champ = "niveau" if operation == "Volume" else "recherche"
            intention["slots"] = {champ: {"value": valeur}}
        envoyer = commande_groupe if partout and _groupe_existant(service, profil, zones) else commande_pieces
        message = envoyer(service, profil, intention, zones if partout else [zone], selection=selection)
    else:
        message = option(service, profil, zone, operation, valeur)
    if not partout:
        memoriser(profil, zone)
    return message
