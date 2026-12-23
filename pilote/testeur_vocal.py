"""Vérification silencieuse du modèle français, sans simulation de skill ni ordre audio."""
from dataclasses import dataclass

import assistant_alexa as assistant
import modele_pieces as voix
from connexion_pc import ErreurPC
from console_pc import ask, manifeste
from lambda_function import Refus
from raccourcis_pc import decoder_raccourci, nom_intention, selectionner


_LIBELLES = {
    "Titre": "Titre", "Artiste": "Artiste", "Album": "Album", "Playlist": "Playlist",
    "Musique": "Titre ou artiste", "Volume": "Volume", "Monter": "Monter le volume",
    "Baisser": "Baisser le volume", "Pause": "Pause", "Reprendre": "Reprise",
    "Suivant": "Titre suivant", "Precedent": "Titre précédent", "Arreter": "Arrêt",
    "Aleatoire": "Lecture aléatoire", "Ordre": "Ordre normal", "RepeterTitre": "Répéter le titre",
    "RepeterFile": "Répéter la file", "FinRepetition": "Fin de la répétition", "Muet": "Sourdine",
    "Son": "Rétablir le son", "Info": "Titre en cours", "Favori": "Favori", "Ajouter": "Ajout à la file",
    "Minuterie": "Arrêt différé", "AnnulerMinuterie": "Annuler la minuterie", "Transferer": "Transfert",
    "Choisir": "Choix de la pièce",
}
_SLOTS = ("recherche", "niveau", "minutes", "zone", "destination")
_SYNCHRO = "Synchronisez les pièces dans Commandes Alexa avec cette version de Studio Maison."
_ECHEC = "Vérifiez la connexion Amazon et la compilation du modèle français, puis relancez le test."


@dataclass(frozen=True)
class Cas:
    phrase: str
    action: str
    zone: str
    valeur: str = ""
    alternative: str = ""
    raccourci: str = ""


def _cas(zones, raccourcis=()):
    """Vérifier les commandes, les raccourcis et chaque nom de pièce prononcé seul."""
    zone = zones[0]
    formes = list(voix._formulations(zone))
    lieu, origine = formes[1] if len(formes) > 1 else formes[0]
    variante = formes[2][0] if len(formes) > 2 else formes[0][0]
    cas = [
        Cas(f"coupe le son {lieu}", "Muet", zone, alternative=f"mets en sourdine {lieu}"),
        Cas(f"stop {lieu}", "Arreter", zone, alternative=f"arrête la musique {lieu}"),
        Cas(f"mets en pause {variante}", "Pause", zone, alternative=f"pause {lieu}"),
        Cas(f"baisse le son {variante}", "Baisser", zone, alternative=f"baisse le volume {origine}"),
        Cas(f"plus fort {lieu}", "Monter", zone, alternative=f"monte le volume {origine}"),
        Cas(f"moins fort {lieu}", "Baisser", zone, alternative=f"baisse le volume {origine}"),
        Cas(f"mets du daft punk {lieu}", "Artiste", zone, "daft punk", f"joue {lieu} l'artiste daft punk"),
        Cas(f"joue get lucky {lieu}", "Musique", zone, "get lucky", voix.exemple(zone)),
        Cas(f"relance la musique {lieu}", "Reprendre", zone, alternative=f"reprends la lecture {lieu}"),
        Cas(f"remets le son {lieu}", "Son", zone, alternative=f"désactive la sourdine {lieu}"),
        Cas(f"mets la playlist jazz {lieu}", "Playlist", zone, "jazz", f"joue {lieu} la playlist jazz"),
        Cas(f"règle le volume {origine} à quatre pour cent", "Volume", zone, "4"),
        Cas(voix.exemple(zone), "Titre", zone, "get lucky"),
        Cas(f"joue {lieu} l'artiste daft punk", "Artiste", zone, "daft punk"),
        Cas(f"joue {lieu} l'album random access memories", "Album", zone, "random access memories"),
        Cas(f"passe au titre suivant {lieu}", "Suivant", zone),
        Cas(f"passe au titre précédent {lieu}", "Precedent", zone),
        Cas(f"arrête la musique {lieu}", "Arreter", zone),
    ]
    cas.extend(Cas(voix.exemple(z), "Titre", z, "get lucky") for z in zones[1:])
    cas.extend(Cas(r["phrase"], r["action"], r["zone"], r["valeur"].casefold(),
                   raccourci=nom_intention(r)) for r in sorted(raccourcis, key=nom_intention))
    for zone in zones:
        nom = voix._oral(zone)
        cas.append(Cas(nom, "Choisir", zone, alternative=f"pour {nom}"))
    return cas


def _configuration(profil):
    zones = profil.get("zones_alexa")
    preuve = profil.get("modele_alexa")
    skill = profil.get("skill")
    if (not isinstance(skill, str) or not assistant.SKILL.fullmatch(skill)
            or not isinstance(preuve, dict) or preuve.get("version") not in ("1.3", "1.4")
            or not isinstance(zones, list) or not zones
            or set(zones) != set(voix.zones_actives(profil))):
        raise Refus(_SYNCHRO)
    raccourcis = selectionner(profil, zones)
    if sorted(raccourcis, key=nom_intention) != sorted(profil.get("raccourcis_alexa", []), key=nom_intention):
        raise Refus(_SYNCHRO)
    modele = voix.generer(zones, raccourcis)["interactionModel"]
    normalise = assistant._normaliser(modele)
    if (not normalise or normalise[0] != "studio maison"
            or preuve.get("empreinte") != assistant._empreinte(normalise)):
        raise Refus(_SYNCHRO)
    # Pour reprendre la même série dans les processus successifs du bureau, lier
    # aussi l’ordre des pièces, la skill et le foyer. Aucun identifiant n’est renvoyé.
    version = assistant._empreinte([skill, profil["serveur"], zones, preuve["empreinte"]])
    return skill, zones, modele, normalise, version


def _verifier_amazon(skill, normalise):
    # Le manifeste contrôle le nom français et l’unicité du service. Le tunnel
    # peut rester actif : le profileur ne fait aucun appel au relais.
    if not assistant.profil_present():
        raise Refus("Connectez le compte développeur dans Installation → Alexa.")
    manifeste(skill)
    distant, _ = assistant._modele_distant(skill)
    if distant != normalise:
        raise Refus(_SYNCHRO)
    if assistant._statut_compilation(skill) not in ("", "SUCCEEDED"):
        raise Refus("Attendez la confirmation de compilation dans la console Amazon et relancez le test.")


def _local(modele, zones, profil=None):
    """Résoudre chaque intention avec de faux paramètres, sans ouvrir de lecteur."""
    valeurs = dict(recherche="get lucky", niveau="4", minutes="10",
                   zone=zones[0], destination=zones[-1])
    lieux = {voix._suffixe(zone): zone for zone in zones}
    lieux.update(Piece=zones[0], Ici=None, Partout=zones[0] if len(zones) == 1 else "*")
    nombre = 0
    for intention in modele["languageModel"]["intents"]:
        nom = intention["name"]
        if nom.startswith("AMAZON."):
            continue
        if nom.startswith("Raccourci"):
            if not profil or intention.get("slots") or len(intention.get("samples", [])) != 1:
                raise Refus(_SYNCHRO)
            decoder_raccourci({"name": nom}, profil)
            nombre += 1
            continue
        slots = {s["name"]: {"value": valeurs[s["name"]]} for s in intention.get("slots", [])}
        if len(zones) == 1 and nom in ("TransfererIci", "TransfererPiece"):
            # Ces énoncés permettent de distinguer transfert et reprise même
            # sur un foyer à une seule pièce. Le décodeur doit les refuser.
            try:
                voix.decoder(dict(name=nom, slots=slots), zones)
            except Refus:
                nombre += 1
                continue
            raise Refus("Le modèle tente un transfert sans seconde pièce.")
        resultat = voix.decoder(dict(name=nom, slots=slots), zones)
        action = resultat["action"]
        champ = next((cle for cle in ("recherche", "niveau", "minutes") if cle in slots), None)
        if (action not in _LIBELLES or not nom.startswith(action)
                or resultat["zone"] != lieux[nom[len(action):]]
                or (resultat.get("valeur") or "") != valeurs.get(champ, "")
                or (resultat.get("destination") or "") != (zones[-1] if "destination" in slots else "")
                or not intention.get("samples")):
            raise Refus("Le modèle français local est incohérent. Vérifiez l’installation.")
        nombre += 1
    return nombre


def preparer(profil):
    """Vérifier la correspondance avec le brouillon avant toute phrase de test."""
    try:
        skill, zones, modele, normalise, version = _configuration(profil)
        local = _local(modele, zones, profil)
        _verifier_amazon(skill, normalise)
        return dict(ok=True, message="", total=len(_cas(zones, profil.get("raccourcis_alexa", []))),
                    local=local, version=version)
    except Refus as erreur:
        return dict(ok=False, message=str(erreur), total=0, local=0, version="")
    except (ErreurPC, KeyError, TypeError, ValueError, OSError, AttributeError, IndexError):
        return dict(ok=False, message=_ECHEC, total=0, local=0, version="")


def _libelle(action, zone, valeur=""):
    lieu = zone or "pièce implicite"
    if lieu == "*":
        lieu = "toutes les pièces"
    return " · ".join(t for t in (_LIBELLES[action], lieu, valeur) if t)


def _comparer(cas, corps, zones, profil=None):
    if not isinstance(corps, dict) or not ("selectedIntent" in corps or "sessionEnded" in corps):
        raise ErreurPC(_ECHEC)
    choix = corps.get("selectedIntent") or {}
    nom = choix.get("name")
    if not nom or nom.startswith("AMAZON."):
        return "refus", ("Fermeture du dialogue" if nom in ("AMAZON.StopIntent", "AMAZON.CancelIntent",
                                                           "AMAZON.NavigateHomeIntent") else "Aucune commande audio")
    # Transmettre uniquement les valeurs brutes autorisées, exactement comme relais_pc.js.
    champs = choix.get("slots") or {}
    slots = {}
    for champ in _SLOTS:
        valeur = (champs.get(champ) or {}).get("value")
        if isinstance(valeur, str):
            slots[champ] = {"value": valeur}
    try:
        intention = dict(name=nom, slots=slots)
        if nom.startswith("Raccourci"):
            commande = decoder_raccourci(intention, profil or {})
        else:
            commande = voix.decoder(intention, zones)
    except Refus:
        return "refus", "Commande refusée par le relais"
    action, zone = commande["action"], commande["zone"]
    if action not in _LIBELLES or zone not in (*zones, None, "*"):
        return "refus", "Commande inconnue"
    # Ne jamais afficher du texte libre reçu d’Amazon, même en cas d’écart.
    identique = " ".join((commande.get("valeur") or "").casefold().split()) == cas.valeur
    conforme = (action == cas.action and zone == cas.zone and identique and not commande.get("destination")
                and (nom if nom.startswith("Raccourci") else "") == cas.raccourci)
    observe = _libelle(action, zone, cas.valeur if identique else "paramètre différent")
    return ("conforme" if conforme else "confusion"), observe


def tester(profil, version, index):
    """Un appel par phrase pour que le bureau puisse arrêter la série entre deux essais."""
    total = 0
    if type(index) is not int:
        return dict(ok=False, message="Indice de phrase invalide.", index=-1, total=0)
    try:
        skill, zones, _, normalise, actuelle = _configuration(profil)
        cas = _cas(zones, profil.get("raccourcis_alexa", []))
        total = len(cas)
        if actuelle != version or not 0 <= index < total:
            raise Refus("La série de test a changé. Relancez le contrôle depuis le début.")
        cible = cas[index]
        reponse = ask(skill, "profile-nlu", "--locale", "fr-FR", "--utterance", cible.phrase,
                      "--full-response")
        if reponse.get("statusCode") != 200:
            raise ErreurPC(_ECHEC)
        classe, observe = _comparer(cible, reponse["body"], zones, profil)
        if index + 1 == total:
            _verifier_amazon(skill, normalise)
        conforme = classe == "conforme"
        conseil = ""
        if not conforme:
            conseil = (f"Essayez « {cible.alternative} »." if cible.alternative else
                       "Évitez cette formulation et vérifiez le modèle dans Commandes Alexa.")
        return dict(ok=True, index=index, total=total, message="", conforme=conforme, classe=classe,
                    phrase=cible.phrase, attendu=_libelle(cible.action, cible.zone, cible.valeur),
                    observe=observe, conseil=conseil)
    except Refus as erreur:
        return dict(ok=False, message=str(erreur), index=index, total=total)
    except (ErreurPC, KeyError, TypeError, ValueError, OSError, AttributeError, IndexError):
        return dict(ok=False, message=_ECHEC, index=index, total=total)
