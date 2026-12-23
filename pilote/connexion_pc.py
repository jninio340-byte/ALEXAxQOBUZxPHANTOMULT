"""Connexion Windows à Music Assistant sur un réseau privé de confiance."""
import ctypes
from ctypes import wintypes
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
from ipaddress import IPv4Address, IPv4Network
import json
import os
from pathlib import Path
import secrets
import shutil
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser


RUNTIME = Path(__file__).resolve().parents[1] / "runtime"


def runtime_embarque():
    return RUNTIME.is_dir()


def runtime_alexa():
    """Les programmes livrés avec l’application sont séparés du profil Windows."""
    return RUNTIME / "alexa" if runtime_embarque() else dossier_pc().parent


def node_pc():
    if not runtime_embarque():
        return shutil.which("node")
    exe = RUNTIME / "node" / "node.exe"
    return str(exe) if exe.is_file() else None


def script_ask():
    return runtime_alexa() / "outils" / "node_modules" / "ask-cli" / "dist" / "bin" / "ask.js"


class ErreurPC(Exception):
    """Message sans URL d’autorisation, jeton ni réponse brute du serveur."""


def dossier_pc():
    dossier = (Path(os.environ["LOCALAPPDATA"]) / "StudioMaison" / "Alexa" / "pc").resolve()
    if dossier.is_relative_to(Path(__file__).resolve().parents[1]) or any(
            (p / ".git").exists() for p in (dossier, *dossier.parents)):
        raise ErreurPC("Le dossier privé du lecteur doit être hors de Git.")
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def adresse_privee(adresse):
    ip = IPv4Address(adresse)
    if not any(ip in IPv4Network(bloc) for bloc in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ErreurPC("Adresse IPv4 privée de la machine Home Assistant attendue.")
    return str(ip)


class MusicAssistant:
    def __init__(self, adresse, jeton=None, delai=6, *, lecture_envoyee=None):
        self.adresse = adresse_privee(adresse)
        self.jeton = jeton
        self.fin = time.monotonic() + delai
        self.lecture_envoyee = lecture_envoyee

    def verifier_serveur(self, attendu=None):
        # Détecter une réattribution DHCP avant le premier envoi du jeton.
        connexion = HTTPConnection(self.adresse, 8095, timeout=2)
        try:
            connexion.request("GET", "/info")
            reponse = connexion.getresponse()
            info = json.loads(reponse.read(65536)) if reponse.status == 200 else {}
            identifiant = info.get("server_id") if isinstance(info, dict) else None
            if not isinstance(identifiant, str) or not identifiant or (attendu and attendu != identifiant):
                raise ErreurPC("Le serveur Music Assistant a changé. Vérifiez la VM avant de reconnecter le PC.")
            return identifiant
        except (HTTPException, OSError, ValueError):
            raise ErreurPC("Impossible d’identifier le serveur Music Assistant.") from None
        finally:
            connexion.close()

    def __call__(self, commande, **args):
        debut = time.monotonic()
        reste = self.fin - debut
        recherche = commande == "music/search"
        lecture = commande == "player_queues/play_media" and args.get("option") == "replace"
        suivre = self.lecture_envoyee is not None and (recherche or lecture)
        if reste < 0.15:
            if suivre:
                raise ErreurPC("La préparation a pris trop de temps. Aucune lecture envoyée.")
            raise ErreurPC("Délai dépassé. Vérifiez le lecteur avant de répéter.")
        entetes = {"Content-Type": "application/json"}
        if self.jeton:
            entetes["Authorization"] = "Bearer " + self.jeton
        corps = json.dumps({"message_id": secrets.token_hex(8), "command": commande, "args": args})
        connexion = HTTPConnection(self.adresse, 8095, timeout=reste)
        etape, bilan = "envoi", "refus"
        try:
            connexion.request("POST", "/api", corps, entetes)
            etape = "attente"
            if lecture and suivre:
                # Aucun délai supplémentaire pour décider ou envoyer un ordre.
                # Seule la réponse à cet unique POST peut dépasser les 6 secondes.
                self.lecture_envoyee()
                if connexion.sock is not None:
                    connexion.sock.settimeout(max(0.15, self.fin + 10 - time.monotonic()))
            reponse = connexion.getresponse()
            if reponse.status in (401, 403):
                raise ErreurPC("Autorisez à nouveau Music Assistant sur ce PC.")
            if not 200 <= reponse.status < 300:
                raise ErreurPC(f"Music Assistant a refusé la commande (HTTP {reponse.status}).")
            etape = "reception"
            data = reponse.read(4 * 1024 * 1024 + 1)
            if len(data) > 4 * 1024 * 1024:
                raise ErreurPC("Réponse trop longue de Music Assistant.")
            etape = "decodage"
            objet = json.loads(data) if data else None
            if isinstance(objet, dict) and objet.get("error_code"):
                raise ErreurPC("La commande a échoué dans Music Assistant.")
            bilan = "ok"
            return objet
        except TimeoutError:
            bilan = "delai"
            if recherche:
                raise ErreurPC("La recherche Qobuz a pris trop de temps.") from None
            if lecture and etape != "envoi":
                raise ErreurPC("Lecture envoyée mais pas encore confirmée. Vérifiez le lecteur avant de répéter.") from None
            raise ErreurPC("Music Assistant tarde à répondre. Vérifiez le lecteur avant de répéter.") from None
        except ValueError:
            bilan = "reponse_invalide"
            raise ErreurPC("Réponse illisible de Music Assistant. Vérifiez le lecteur avant de répéter.") from None
        except (HTTPException, OSError):
            bilan = "connexion"
            if lecture and etape != "envoi":
                raise ErreurPC("Connexion interrompue après envoi. Vérifiez la lecture avant de répéter.") from None
            raise ErreurPC("La connexion à Music Assistant a été interrompue.") from None
        finally:
            connexion.close()
            if suivre:
                _diagnostic_lecture("recherche" if recherche else "lecture", etape, bilan, debut)


def _diagnostic_lecture(operation, etape, bilan, debut):
    """Dernier incident local seulement. Aucun argument, titre, identifiant ou contenu réseau."""
    duree = round((time.monotonic() - debut) * 1000)
    if bilan == "ok" and duree < 4000:
        return
    try:
        fichier = dossier_pc() / "delai-lecture.json"
        temporaire = fichier.with_suffix("." + secrets.token_hex(8) + ".part")
        try:
            temporaire.write_text(json.dumps(dict(operation=operation, etape=etape,
                                                   bilan=bilan, duree_ms=duree)), encoding="ascii")
            temporaire.replace(fichier)
        finally:
            temporaire.unlink(missing_ok=True)
    except (OSError, ErreurPC):
        pass  # Ne jamais faire échouer une commande à cause du diagnostic.


class _Blob(ctypes.Structure):
    _fields_ = [("taille", wintypes.DWORD), ("donnees", ctypes.c_void_p)]


def _dpapi(data, proteger):
    # DPAPI de l’utilisateur Windows actuel. Aucun jeton en clair dans un fichier ou un argument.
    tampon = ctypes.create_string_buffer(data)
    source = _Blob(len(data), ctypes.addressof(tampon))
    sortie = _Blob()
    fonction = (ctypes.windll.crypt32.CryptProtectData if proteger
                else ctypes.windll.crypt32.CryptUnprotectData)
    if not fonction(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(sortie)):
        raise ErreurPC("Impossible d’utiliser le profil privé de cette session Windows.")
    try:
        return ctypes.string_at(sortie.donnees, sortie.taille)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(sortie.donnees))


def enregistrer_profil(profil):
    data = _dpapi(json.dumps(profil).encode(), True)
    chemin = dossier_pc() / "lecteur.dpapi"
    temporaire = chemin.with_suffix("." + secrets.token_hex(8) + ".part")
    temporaire.write_bytes(data)
    temporaire.replace(chemin)


def charger_profil():
    fichier = dossier_pc() / "lecteur.dpapi"
    if not fichier.is_file():
        raise ErreurPC("Connectez d’abord le lecteur dans le lanceur Studio Maison.")
    return json.loads(_dpapi(fichier.read_bytes(), False))


class _Retour(BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        codes = parse_qs(url.query, keep_blank_values=True).get("code", [])
        if (self.headers.get("Host") != self.server.hote or url.path != self.server.chemin
                or len(codes) != 1 or not 16 <= len(codes[0]) <= 4096
                or not codes[0].isascii() or not codes[0].isprintable()):
            self.send_error(400)
            return
        self.server.jeton = codes[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(("<!doctype html><meta charset=utf-8><title>Studio maison</title>"
                           "<script>history.replaceState(null,'','/')</script>"
                           "<h1>Studio maison</h1><p>Autorisation reçue. Vous pouvez fermer cet onglet."
                           " Si vous utilisez le lecteur Web, gardez son onglet ouvert.</p>").encode())


def autoriser(adresse):
    """Recevoir une nouvelle session MA par le flux Home Assistant officiel."""
    adresse = adresse_privee(adresse)
    with HTTPServer(("127.0.0.1", 0), _Retour) as serveur:
        serveur.hote = f"127.0.0.1:{serveur.server_port}"
        serveur.chemin = "/" + secrets.token_urlsafe(24)
        serveur.jeton = None
        serveur.timeout = 1
        retour = "http://" + serveur.hote + serveur.chemin
        auth = MusicAssistant(adresse)("auth/authorization_url",
                                        provider_id="homeassistant", return_url=retour)
        lien = auth.get("authorization_url") if isinstance(auth, dict) else None
        if not lien:
            raise ErreurPC("L’autorisation via Home Assistant est indisponible.")
        url = urlsplit(lien)
        if (url.scheme != "http" or url.hostname != adresse or url.port not in (None, 80, 8123)
                or url.username is not None or url.password is not None or url.path != "/auth/authorize"):
            raise ErreurPC("Le serveur de connexion ne correspond pas à la VM indiquée.")
        print("Confirmez la connexion locale dans Home Assistant.", flush=True)
        if not webbrowser.open(lien):
            raise ErreurPC("Impossible d’ouvrir le navigateur.")
        limite = time.monotonic() + 300
        while time.monotonic() < limite and serveur.jeton is None:
            serveur.handle_request()
        if not serveur.jeton:
            raise ErreurPC("Délai de connexion écoulé.")
        return serveur.jeton
