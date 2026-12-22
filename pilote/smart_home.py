"""Association locale facultative de Home Assistant, scripts et commandes autorisées."""
from http.client import HTTPConnection, HTTPException
import json
import re
import secrets
import time

from commandes_pc import option, priorite_utilisateur
from connexion_pc import ErreurPC, MusicAssistant, adresse_privee, charger_profil, dossier_pc
from ecoute_ha import etat_ecoute
from foyer_prive import fichier, lire, sauver, verifier
from lambda_function import MEDIA, NAMES, Refus
from memoire_pc import _verrou
from pieces_pc import commande_pieces
from scripts_ha import commandes, synchroniser, verifier_commande


_SLUG = r"studio_maison_[a-f0-9]{32}"
_ERREUR = "Vérifiez le serveur Home Assistant et son accès local."
_ACCES = "Accès Home Assistant refusé. Vérifiez le jeton et les droits d’administration."
_MAXIMUM = 16 * 1024 * 1024


def _client(profil, port, jeton):
    adresse = adresse_privee(profil["adresse"])
    if (not profil.get("serveur") or type(port) is not int or port not in (80, 8123)
            or not isinstance(jeton, str) or not re.fullmatch(r"[a-zA-Z0-9._~+/-]{1,8192}={0,2}", jeton)):
        raise Refus("Vérifiez le port et le jeton personnel Home Assistant.")
    fin = time.monotonic() + 550
    derniere = None

    def api(methode, chemin, corps=None):
        nonlocal derniere
        config = re.fullmatch("/api/config/script/config/" + _SLUG, chemin)
        unique = re.fullmatch(r"/api/states/script\." + _SLUG, chemin)
        if not ((methode == "GET" and (unique or config or chemin in ("/api/config", "/api/states")))
                or (config and methode in ("POST", "DELETE"))):
            raise Refus("Cette opération Home Assistant n’est pas prévue.")
        if time.monotonic() > fin:
            raise ErreurPC("Le délai est dépassé. Actualisez l’aperçu pour reprendre.")
        # L’API utilisée est celle du même serveur local que Music Assistant.
        # Aucun suivi de redirection, ni jeton transmis à une adresse saisie librement.
        if derniere is None or methode != "GET" or time.monotonic() - derniere > 8:
            verifier(profil)
            if MusicAssistant(adresse).verifier_serveur(profil["serveur"]) != profil["serveur"]:
                raise ErreurPC("Le serveur du foyer a changé.")
            derniere = time.monotonic()
        connexion = HTTPConnection(adresse, port, timeout=9)
        try:
            entetes = {"Authorization": "Bearer " + jeton, "Content-Type": "application/json"}
            flux = json.dumps(corps).encode() if corps is not None else None
            connexion.request(methode, chemin, flux, entetes)
            r = connexion.getresponse()
            if r.status in (401, 403):
                raise ErreurPC(_ACCES)
            if r.status == 404 and methode == "GET" and (unique or config):
                return None
            if r.status != 200:
                raise ErreurPC(f"Home Assistant n’a pas confirmé la demande (HTTP {r.status}). Actualisez l’aperçu.")
            taille = _MAXIMUM if chemin == "/api/states" else 1024 * 1024
            reponse = r.read(taille + 1)
            if len(reponse) > taille:
                raise ErreurPC("La réponse de Home Assistant est trop volumineuse.")
            data = json.loads(reponse)
            if not isinstance(data, list if chemin == "/api/states" else dict):
                raise ErreurPC("Réponse inattendue de Home Assistant.")
            return data
        except (HTTPException, OSError, UnicodeError, ValueError):
            raise ErreurPC(_ERREUR) from None
        finally:
            connexion.close()
    return api


def etat_smart(profil):
    try:
        cfg = lire(profil, "smart-home")
        if not cfg:
            return dict(associe=False, port=80, ecoute=False, etat="Home Assistant à associer.", nb_scripts=0)
        suivi = etat_ecoute(profil)
        nombre = len(commandes(profil, cfg))
        texte = suivi["message"] if nombre else "Aucun script actif. Vérifiez l’aperçu."
        return dict(associe=True, port=cfg["port"], ecoute=bool(nombre and suivi["en_ligne"]),
                    etat=texte, nb_scripts=nombre)
    except (OSError, ErreurPC, Refus, TypeError, KeyError, ValueError):
        return dict(associe=False, port=80, ecoute=False, etat=_ERREUR, nb_scripts=0)


def configuration_ecoute(profil):
    cfg = lire(profil, "smart-home")
    if not cfg:
        return None
    return dict(adresse=profil["adresse"], port=cfg["port"], jeton=cfg["jeton"],
                evenement=cfg["evenement"], codes=list(commandes(profil, cfg)))


def executer_script(profil, code):
    """Un événement HA n’est jamais une demande Alexa. Seul un code local est accepté."""
    if not isinstance(code, str) or not re.fullmatch("[a-f0-9]{64}", code):
        return False
    with _verrou(dossier_pc() / "smart-home.lock", 0) as libre:
        if not libre:
            return False
        verifier(profil)
        cfg = lire(profil, "smart-home")
        if not cfg:
            return False
        ordre = verifier_commande(_client(profil, cfg["port"], cfg["jeton"]), profil, cfg, code)
        zone, operation, valeur = ordre["zone"], ordre["action"], ordre["valeur"]
        service = MusicAssistant(profil["adresse"], profil["jeton"])
        service.verifier_serveur(profil["serveur"])
        if operation in ("Muet", "Son", "Minuterie"):
            option(service, profil, zone, operation, valeur)
        elif operation + "Salon" in NAMES and operation != "Transferer":
            priorite_utilisateur(profil, [zone], operation)
            intention = dict(name=operation + "Salon")
            if operation in MEDIA or operation == "Volume":
                champ = "niveau" if operation == "Volume" else "recherche"
                intention["slots"] = {champ: {"value": valeur}}
            commande_pieces(service, profil, intention, [zone])
        else:
            return False
        return True


def _connecter(profil, requete, precedent):
    if not isinstance(requete.get("adresse"), str) or requete["adresse"] != profil["adresse"]:
        raise Refus("L’adresse a changé. Vérifiez le foyer avant de reprendre.")
    port, jeton = requete.get("port"), requete.get("jeton")
    api = _client(profil, port, jeton)
    controle = api("GET", "/api/config")
    if not isinstance(controle, dict) or "script" not in (controle.get("components") or []):
        raise ErreurPC("Vérifiez l’intégration Script de Home Assistant.")
    # Vérifier la permission de lecture de l’éditeur sans modifier de script.
    api("GET", "/api/config/script/config/studio_maison_" + secrets.token_hex(16))
    cfg = precedent or dict(evenement="studio_maison_" + secrets.token_hex(16), scripts={})
    sauver(profil, "smart-home", dict(cfg, port=port, jeton=jeton))
    return dict(ok=True, message="Accès Home Assistant vérifié. Choisissez les scripts à synchroniser.")


def executer(requete):
    profil = charger_profil()
    action = requete["action"]
    with _verrou(dossier_pc() / "smart-home.lock") as libre:
        if not libre:
            raise Refus("Une opération Home Assistant est déjà en cours. Réessayez dans un instant.")
        verifier(profil)
        if action == "smart_oublier":
            fichier(profil, "smart-home").unlink(missing_ok=True)
            retour = dict(ok=True, message="Accès local retiré. Révoquez le jeton dédié dans Home Assistant.")
        else:
            cfg = lire(profil, "smart-home")
            if action == "smart_connecter":
                retour = _connecter(profil, requete, cfg)
            elif action in ("smart_apercu", "smart_synchroniser", "smart_retirer") and cfg:
                version = requete.get("version")
                if action != "smart_apercu" and (
                        not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{64}", version)):
                    raise Refus("Actualisez l’aperçu des scripts avant de poursuivre.")
                api = _client(profil, cfg["port"], cfg["jeton"])
                retour = synchroniser(api, profil, cfg, action.removeprefix("smart_"),
                                      lambda valeur: sauver(profil, "smart-home", valeur),
                                      selection=requete.get("selection"), version=version)
            else:
                raise Refus("Associez d’abord Home Assistant à cette installation.")
        return dict(retour, smart_home=etat_smart(profil))
