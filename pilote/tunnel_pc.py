"""Paramètres du connecteur Cloudflare dédié au relais Alexa du foyer."""
import base64
import json
import os
import re
import secrets
from uuid import UUID

from connexion_pc import ErreurPC, enregistrer_profil
from console_pc import restaurer


PORT_RELAIS = "17831"
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_INVALIDE = "Indiquez le nom public du tunnel, sans port ni chemin."


def _hote(saisie):
    if not isinstance(saisie, str) or not saisie.isascii():
        raise ErreurPC(_INVALIDE)
    nom = saisie.strip().lower().removeprefix("https://").removesuffix("/")
    morceaux = nom.split(".")
    if (len(nom) > 253 or len(morceaux) < 2 or not all(_LABEL.fullmatch(s) for s in morceaux)
            or not re.fullmatch("[a-z]{2,63}", morceaux[-1])
            or morceaux[-1] in ("localhost", "local", "internal", "localdomain", "arpa")
            or morceaux[-2:] == ["trycloudflare", "com"]):
        raise ErreurPC(_INVALIDE)
    return nom


def _jeton(saisie):
    # Cloudflared attend le jeton du tunnel (base64 JSON), pas une clé API ni la
    # commande d'installation d'un service Windows. Ne jamais citer la saisie.
    try:
        if not isinstance(saisie, str) or not 1 <= len(saisie) <= 8192:
            raise ValueError
        valeur = saisie.strip()
        donnees = json.loads(base64.b64decode(valeur, validate=True))
        if (not re.fullmatch("[a-fA-F0-9]{32}", donnees["a"]) or not UUID(donnees["t"]).int
                or not base64.b64decode(donnees["s"], validate=True)):
            raise ValueError
        return valeur
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise ErreurPC("Copiez uniquement le jeton du tunnel Cloudflare de ce foyer.") from None


def tunnel_fixe(profil):
    """Un profil incomplet ne doit jamais provoquer un basculement vers un tunnel aléatoire."""
    if "tunnel" not in profil:
        return None
    cfg = profil["tunnel"]
    if (not isinstance(cfg, dict) or not isinstance(cfg.get("route"), str)
            or not re.fullmatch("[a-f0-9]{48}", cfg["route"])):
        raise ErreurPC("Enregistrez à nouveau le tunnel fixe dans Studio Maison.")
    return dict(hote=_hote(cfg.get("hote")), jeton=_jeton(cfg.get("jeton")), route=cfg["route"])


def etat_tunnel(profil):
    """Seules les propriétés publiques sont destinées au bureau."""
    if "tunnel" not in profil:
        return dict(fixe=False, hote="")
    # Même si une configuration est incomplète, laisser le bureau la retirer
    # ou la corriger. La validation intégrale reste obligatoire au lancement.
    cfg = profil["tunnel"]
    try:
        nom = _hote(cfg.get("hote")) if isinstance(cfg, dict) else ""
    except ErreurPC:
        nom = ""
    return dict(fixe=True, hote=nom)


def configurer_tunnel(profil, fixe, hote="", jeton=""):
    """À appeler sous le verrou du relais arrêté. Le profil est protégé par DPAPI."""
    if type(fixe) is not bool:
        raise ErreurPC("Choisissez le mode du tunnel Cloudflare.")
    ancien = profil.get("tunnel")
    nouveau = None
    if fixe:
        nom = _hote(hote)
        meme_hote = isinstance(ancien, dict) and ancien.get("hote") == nom
        secret = _jeton(ancien.get("jeton") if meme_hote and jeton == "" else jeton)
        route = ancien.get("route") if meme_hote else None
        if not isinstance(route, str) or not re.fullmatch("[a-f0-9]{48}", route):
            route = secrets.token_hex(24)
        nouveau = dict(hote=nom, jeton=secret, route=route)
    if nouveau != ancien or ("tunnel" in profil and not fixe):
        # Ne perdre ni la référence à l'ancien point d'entrée, ni les moyens
        # de le restaurer si Amazon n'a pas confirmé la modification.
        if profil.get("temporaire"):
            restaurer(profil)
        copie = profil.copy()
        if nouveau:
            copie["tunnel"] = nouveau
        else:
            copie.pop("tunnel", None)
        enregistrer_profil(copie)
        profil.clear()
        profil.update(copie)
    return etat_tunnel(profil)


def environnement():
    """Ne pas hériter d'un autre connecteur ni communiquer son jeton au relais Node."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("TUNNEL_", "STUDIO_"))}
