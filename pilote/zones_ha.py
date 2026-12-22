"""Importer uniquement les noms des pièces Home Assistant, sans modifier le foyer."""
from http.client import HTTPConnection, HTTPException
import json
import re

from connexion_pc import ErreurPC, MusicAssistant, adresse_privee
from lambda_function import Refus
from pieces_pc import cle_nom, nom_piece


MODELE_ZONES = "{{ areas() | map('area_name') | list | to_json }}"
_LIMITE = 256 * 1024


def _interroger(profil, jeton, port):
    if type(port) is not int or port not in (80, 8123):
        raise ErreurPC("Choisissez le port Home Assistant 80 ou 8123.")
    if len(jeton) > 8192 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", jeton):
        raise ErreurPC("Collez uniquement le jeton personnel Home Assistant.")
    try:
        if not isinstance(profil["adresse"], str):
            raise TypeError
        adresse = adresse_privee(profil["adresse"])
        serveur = profil["serveur"]
    except (KeyError, TypeError, ValueError):
        raise ErreurPC("Vérifiez le serveur associé au foyer.") from None
    # Même contrôle qu'avant l'envoi d'un accès Music Assistant. Le jeton HA ne
    # doit pas être communiqué à Music Assistant, ni suivre une redirection.
    if (not isinstance(serveur, str) or not serveur.strip()
            or MusicAssistant(adresse).verifier_serveur(serveur) != serveur):
        raise ErreurPC("Vérifiez le serveur associé au foyer.")
    connexion = HTTPConnection(adresse, port, timeout=8)
    try:
        connexion.request("POST", "/api/template", json.dumps({"template": MODELE_ZONES}),
                          {"Authorization": "Bearer " + jeton, "Content-Type": "application/json"})
        reponse = connexion.getresponse()
        if reponse.status in (401, 403):
            raise ErreurPC("Accès refusé. Vérifiez le jeton administrateur ou utilisez le modèle sans jeton.")
        if reponse.status != 200:
            raise ErreurPC("Home Assistant n’a pas rendu le modèle. Vérifiez le port.")
        donnees = reponse.read(_LIMITE + 1)
        if len(donnees) > _LIMITE:
            raise ErreurPC("La réponse de Home Assistant est trop volumineuse.")
        return donnees.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise ErreurPC("Impossible de lire les pièces. Vérifiez Home Assistant et le port choisi.") from None
    finally:
        connexion.close()


def importer_zones(profil, saisie, port=80, par_jeton=False):
    """Le collage JSON est local. Seul le mode explicite utilise un accès HA ponctuel."""
    if type(par_jeton) is not bool or not isinstance(saisie, str) or not saisie.strip():
        raise ErreurPC("Renseignez le résultat du modèle ou choisissez l’import avec jeton.")
    texte = saisie.strip()
    if len(texte) > _LIMITE:
        raise ErreurPC("La liste fournie est trop volumineuse.")
    if par_jeton:
        texte = _interroger(profil, texte, port)
    try:
        zones = json.loads(texte)
    except (ValueError, RecursionError):
        zones = None
    if not isinstance(zones, list):
        raise ErreurPC("Une liste JSON des noms de pièces est attendue. Copiez le résultat du modèle.")
    resultat = {}
    for zone in zones:
        if not isinstance(zone, str) or (par_jeton and saisie.strip() in zone):
            continue
        try:
            nom = nom_piece(zone)
            resultat.setdefault(cle_nom(nom), nom)
        except Refus:
            continue
    if zones and not resultat:
        raise ErreurPC("Aucun nom de pièce compatible. Vérifiez les noms dans Home Assistant.")
    return [resultat[cle] for cle in sorted(resultat)]
