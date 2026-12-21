"""Pilote personnel Alexa fr-FR. Un déploiement et une instance HA par foyer.

Python standard uniquement. Le déclencheur Alexa Skills Kit doit être limité
à SKILL_ID. Aucun serveur HTTP public n'est créé par cette fonction.
"""
import http.client
import json
import os
import re
import time
from urllib.parse import urlsplit


MEDIA = {"Titre": "track", "Artiste": "artist", "Album": "album", "Playlist": "playlist"}
COMMANDS = {"Pause": "media_pause", "Arreter": "media_stop", "Suivant": "media_next_track",
            "Precedent": "media_previous_track", "Reprendre": "media_play"}
VOLUME = {"Volume", "Monter", "Baisser"}
ZONES = {"Salon": "Cuisine", "Cuisine": "Salon"}
NAMES = {op + zone: (op, zone) for zone in ZONES
         for op in set(MEDIA) | set(COMMANDS) | VOLUME | {"Transferer"}}
HELP = ("Dites par exemple, joue au salon le titre La Bohème, "
        "ou, transfère la musique dans la cuisine.")


class Refus(Exception):
    """Message prévu pour être lu par Alexa."""


def reply(text, *, link=False, keep_open=False):
    speech = {"type": "PlainText", "text": text}
    response = {"outputSpeech": speech, "shouldEndSession": not keep_open}
    if link:
        response["card"] = {"type": "LinkAccount"}
    if keep_open:
        response["reprompt"] = {"outputSpeech": {"type": "PlainText", "text": HELP}}
    return {"version": "1.0", "response": response}


class HomeAssistant:
    def __init__(self, token):
        url = urlsplit(os.environ["HA_URL"])
        if (url.scheme != "https" or not url.hostname or url.port not in (None, 443)
                or url.username is not None or url.password is not None
                or url.path not in ("", "/") or url.query or url.fragment):
            raise Refus("Vérifiez l’adresse sécurisée du foyer.")
        self.host, self.token = url.hostname, token
        self.deadline = time.monotonic() + 5.5

    def request(self, path, body=None):
        remaining = self.deadline - time.monotonic()
        if remaining < 0.3:
            raise TimeoutError
        conn = http.client.HTTPSConnection(self.host, timeout=remaining)
        try:
            headers = {"Authorization": "Bearer " + self.token, "Content-Type": "application/json"}
            data = None if body is None else json.dumps(body).encode()
            conn.request("GET" if body is None else "POST", "/api/" + path, data, headers)
            res = conn.getresponse()
            # Aucun suivi de redirection, ni journalisation du jeton ou de la réponse.
            if res.status in (401, 403):
                raise PermissionError
            if res.status != 200:
                raise Refus("Home Assistant a refusé la commande. Vérifiez le lecteur et la recherche.")
            if body is None:
                return json.loads(res.read(131072))
        finally:
            conn.close()

    def state(self, entity):
        state = self.request("states/" + entity)
        if state.get("state") in (None, "unavailable", "unknown"):
            raise Refus("Le lecteur est indisponible.")
        members = state.get("attributes", {}).get("group_members") or []
        if any(member != entity for member in members):
            raise Refus("Séparez les zones dans Music Assistant avant cet essai.")
        return state

    def send(self, service, entity, **data):
        self.request("services/" + service, {"entity_id": entity, **data})


def volume(state):
    level = state.get("attributes", {}).get("volume_level")
    if type(level) not in (int, float) or not 0 <= level <= 1:
        raise Refus("Volume inconnu. Vérifiez le lecteur dans Music Assistant.")
    return level * 100


def control(ha, intent):
    op, zone = NAMES[intent["name"]]
    players = {z: os.environ["LECTEUR_" + z.upper()] for z in ZONES}
    if len(set(players.values())) != 2 or not all(
            re.fullmatch(r"media_player\.[a-z0-9_]+", v) for v in players.values()):
        raise Refus("Vérifiez les deux lecteurs du foyer.")
    dst = players[zone]
    cap = int(os.environ.get("PLAFOND_" + zone.upper(), "15"))
    if not 1 <= cap <= 100:
        raise Refus("Vérifiez le plafond de la pièce.")
    slots = intent.get("slots") or {}
    where = "au salon" if zone == "Salon" else "dans la cuisine"
    if op in MEDIA:
        query = (slots.get("recherche", {}).get("value") or "").strip()
        if (not 1 <= len(query) <= 120 or not query.isprintable() or query.isnumeric()
                or any(c in query for c in ("/", "\\", ":", "://")) or query.startswith(".")):
            raise Refus("Donnez un nom de titre, d’artiste, d’album ou de playlist.")
    if op == "Volume":
        raw = slots.get("niveau", {}).get("value") or ""
        if not re.fullmatch(r"[0-9]{1,3}", raw) or int(raw) > cap:
            raise Refus(f"Choisissez un volume de zéro à {cap} pour cent.")
        level = int(raw)

    current = ha.state(dst)
    if op in VOLUME:
        before = volume(current)
        if op == "Monter":
            if before >= cap:
                raise Refus("Le plafond de la pièce est déjà atteint.")
            level = min(cap, round(before) + 2)
        elif op == "Baisser":
            level = max(0, min(cap, round(before) - 2))
        ha.send("media_player/volume_set", dst, volume_level=level / 100)
        return f"Volume demandé {where}, {level} pour cent."

    if op not in {"Pause", "Arreter"} and volume(current) > cap + 0.0001:
        raise Refus("Baissez d’abord le volume de la destination.")
    if op in MEDIA:
        ha.send("music_assistant/play_media", dst, media_type=MEDIA[op],
                media_id=query, enqueue="replace")
        return f"Lecture demandée {where}."
    if op == "Transferer":
        src = players[ZONES[zone]]
        if current["state"] not in ("idle", "off", "standby"):
            raise Refus("La destination est occupée. Arrêtez d’abord sa lecture.")
        if ha.state(src)["state"] != "playing":
            raise Refus("Il faut une lecture en cours dans l’autre pièce.")
        ha.send("music_assistant/transfer_queue", dst, source_player=src, auto_play=True)
        return f"Transfert demandé {where}."
    if op == "Reprendre" and current["state"] != "paused":
        raise Refus("Le lecteur n’est pas en pause.")
    ha.send("media_player/" + COMMANDS[op], dst)
    return f"Commande envoyée {where}."


def lambda_handler(event, context):
    try:
        system = event["context"]["System"]
        expected = os.environ.get("SKILL_ID")
        if not expected or system["application"]["applicationId"] != expected:
            return reply("Cette skill n’est pas autorisée.")
        request = event["request"]
        kind = request["type"]
        if kind == "SessionEndedRequest":
            return {"version": "1.0", "response": {}}
        if kind == "LaunchRequest":
            return reply(HELP, keep_open=True)
        intent = request.get("intent") or {}
        name = intent.get("name")
        if kind != "IntentRequest":
            return reply("Demande non reconnue.")
        if name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            return reply("À bientôt.")
        if name not in NAMES:
            return reply(HELP, keep_open=True)
        token = system.get("user", {}).get("accessToken")
        if not token:
            raise PermissionError
        return reply(control(HomeAssistant(token), intent))
    except PermissionError:
        return reply("Associez votre compte Home Assistant dans l’application Alexa.", link=True)
    except Refus as exc:
        return reply(str(exc))
    except (OSError, http.client.HTTPException):
        return reply("Pas de confirmation. Vérifiez la lecture avant de réessayer.")
    except (ValueError, KeyError, TypeError, AttributeError):
        return reply("Vérifiez les réglages du foyer et la commande.")
