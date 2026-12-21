"""Simulation textuelle hors ligne du modèle fr-FR et de la vraie fonction Lambda.

L'appel au pilote remplace temporairement deux attributs du module. Exécuter
la simulation dans un processus mono-thread, séparé du pilote en production.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unicodedata
from unittest.mock import patch

import lambda_function as pilote


_ENTITES = {"Salon": "media_player.salon_fictif", "Cuisine": "media_player.cuisine_fictive"}
_PLAFOND = 15
_SKILL = "amzn1.ask.skill.simulation"
_NOMBRES = "zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze"
_VALEURS = {mot: str(i) for i, mot in enumerate(_NOMBRES.split())}
_VALEURS["une"] = "1"


def _normaliser(texte):
    lettres = unicodedata.normalize("NFD", texte.casefold().replace("’", "'"))
    return "".join(c for c in lettres if not unicodedata.combining(c))


def _modele():
    fichier = Path(__file__).with_name("fr-FR.json")
    modele = json.loads(fichier.read_text(encoding="utf-8"))["interactionModel"]["languageModel"]
    formes = {}
    for intention in modele["intents"]:
        for exemple in intention["samples"]:
            # Les seules variables du modèle sont le nom recherché et le pourcentage.
            debut, _, fin = exemple.partition(" {")
            champ = fin.partition("}")[0]
            formes[tuple(_normaliser(debut).split())] = intention["name"], champ
    return modele["invocationName"], formes


_INVOCATION, _FORMES = _modele()
_MAX_MOTS = max(map(len, _FORMES))
_PREFIXE = re.compile(
    r"^(?:alexa\b[\s,]*)?"
    r"(?:(?:(?:demande [aà]|dis [aà]|ouvre|lance) )?"
    + re.escape(_INVOCATION) + r"\b[\s,.]*(?:de |d['’]|puis )?)?", re.I,
)
_INTEGREES = {"aide": "AMAZON.HelpIntent", "annule": "AMAZON.CancelIntent",
              "stop": "AMAZON.StopIntent"}


def _reconnaitre(phrase):
    """Reconnaissance déterministe. Seuls les mots de commande sont normalisés."""
    texte = " ".join(phrase.strip(" «»").split()).rstrip(".!?…")
    commande = _PREFIXE.sub("", texte, count=1)
    # La console Alexa transcrit « peux-tu » en deux mots en début de demande.
    commande = re.sub(r"^peux tu ", "peux-tu ", commande, flags=re.I)
    if not commande and _INVOCATION.casefold() in texte.casefold():
        return "LaunchRequest", {}
    mots = commande.split()
    cle = tuple(_normaliser(m) for m in mots)
    for taille in range(min(len(cle), _MAX_MOTS), 0, -1):
        forme = _FORMES.get(cle[:taille])
        if not forme:
            continue
        nom, champ = forme
        if not champ:
            if len(mots) == taille:
                return nom, {}
            continue
        valeur = " ".join(mots[taille:])
        if champ == "niveau":
            valeur = re.sub(r"\s*(?:%|pour ?cent)$", "", _normaliser(valeur)).strip()
            valeur = _VALEURS.get(valeur, valeur)
        return nom, {champ: {"name": champ, "value": valeur}}
    return _INTEGREES.get(" ".join(cle), "AMAZON.FallbackIntent"), {}


@dataclass
class _Lecteur:
    volume: int
    etat: str = "idle"
    pistes: tuple[str, ...] = ()
    position: int = 0

    def arreter(self):
        self.etat, self.pistes, self.position = "idle", (), 0

    def instantane(self):
        return {"state": self.etat, "volume": self.volume, "cap": _PLAFOND,
                "title": self.pistes[self.position - 1] if self.pistes else "",
                "position": self.position, "count": len(self.pistes)}


class _Foyer:
    """Remplace les deux opérations Home Assistant du pilote sans client réseau."""

    def __init__(self, lecteurs):
        self.lecteurs = lecteurs
        self.applique = False

    def state(self, entity):
        lecteur = self.lecteurs[entity]
        return {"state": lecteur.etat, "attributes": {"volume_level": lecteur.volume / 100}}

    def send(self, service, entity, **data):
        lecteur = self.lecteurs[entity]
        if service == "media_player/volume_set":
            lecteur.volume = round(data["volume_level"] * 100)
        elif service == "music_assistant/play_media":
            nom = data["media_id"]
            if data["media_type"] == "track":
                lecteur.pistes = (nom,)
            else:
                lecteur.pistes = tuple(f"{nom} · piste fictive {i}" for i in range(1, 4))
            lecteur.etat, lecteur.position = "playing", 1
        elif service == "music_assistant/transfer_queue":
            source = self.lecteurs[data["source_player"]]
            lecteur.pistes, lecteur.position = source.pistes, source.position
            lecteur.etat = "playing"
            source.arreter()
        elif service == "media_player/media_stop":
            lecteur.arreter()
        elif service == "media_player/media_pause":
            if lecteur.etat != "playing":
                raise pilote.Refus("Aucune lecture en cours dans cette pièce.")
            lecteur.etat = "paused"
        elif service == "media_player/media_play":
            lecteur.etat = "playing"
        elif service in ("media_player/media_next_track", "media_player/media_previous_track"):
            suivant = service == "media_player/media_next_track"
            nouvelle = lecteur.position + (1 if suivant else -1)
            if not 1 <= nouvelle <= len(lecteur.pistes):
                sens = "suivante" if suivant else "précédente"
                raise pilote.Refus(f"Aucune piste {sens} dans la file simulée.")
            lecteur.position = nouvelle
        else:
            raise pilote.Refus("Cette action ne fait pas partie de la simulation.")
        self.applique = True


class Simulation:
    """Un foyer fictif indépendant. Créer une nouvelle instance pour recommencer."""

    def __init__(self):
        self._lecteurs = {_ENTITES["Salon"]: _Lecteur(5), _ENTITES["Cuisine"]: _Lecteur(7)}

    def run(self, phrase):
        nom, reponse, ok = "", "", True
        if phrase.strip():
            nom, slots = _reconnaitre(phrase)
            requete = {"type": "LaunchRequest"} if nom == "LaunchRequest" else {
                "type": "IntentRequest", "intent": {"name": nom, "slots": slots}}
            systeme = {"application": {"applicationId": _SKILL},
                       "user": {"accessToken": "simulation-fictive"}}
            evenement = {"context": {"System": systeme}, "request": requete}
            env = {"SKILL_ID": _SKILL}
            for zone, identifiant in _ENTITES.items():
                env["LECTEUR_" + zone.upper()] = identifiant
                env["PLAFOND_" + zone.upper()] = str(_PLAFOND)
            foyer = _Foyer(self._lecteurs)
            # Ne jamais copier, lire ni modifier l'environnement du processus.
            with patch.object(pilote, "os", SimpleNamespace(environ=env)), \
                    patch.object(pilote, "HomeAssistant", lambda token: foyer):
                resultat = pilote.lambda_handler(evenement, None)
            reponse = resultat["response"]["outputSpeech"]["text"]
            ok = foyer.applique or nom == "LaunchRequest" or nom in _INTEGREES.values()
        pieces = {z: self._lecteurs[e].instantane() for z, e in _ENTITES.items()}
        return {"phrase": phrase, "intent": nom, "reply": reponse, "ok": ok, "rooms": pieces}
