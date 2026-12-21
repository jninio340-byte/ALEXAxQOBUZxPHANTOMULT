"""Passerelle Alexa de développement vers le lecteur Web de ce PC, sous Windows."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from connexion_pc import (ErreurPC, MusicAssistant, autoriser, charger_profil,
                          dossier_pc, enregistrer_profil, node_pc, runtime_alexa)
from console_pc import associer, changer_service, restaurer
from controle_pc import commande_pc
from lambda_function import NAMES, Refus


ACCUEIL = "Studio Maison est prêt. Dites, joue au salon le titre Get Lucky de Daft Punk."
FERMER = {"AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"}


def repondre(texte, ouvert=False):
    contenu = {"outputSpeech": {"type": "PlainText", "text": texte}, "shouldEndSession": not ouvert}
    if ouvert:
        contenu["reprompt"] = {"outputSpeech": {"type": "PlainText", "text": "Quelle commande pour le salon ?"}}
    return {"version": "1.0", "response": contenu}


def traiter(demande):
    try:
        profil = charger_profil()
        if not isinstance(demande, dict) or demande.get("skill") != profil["skill"]:
            return repondre("Cette skill n’est pas autorisée.")
        if demande.get("type") == "SessionEndedRequest":
            return {"version": "1.0", "response": {}}
        compte = demande.get("compte")
        if not isinstance(compte, str) or not re.fullmatch("[a-f0-9]{64}", compte):
            return repondre("Compte Alexa absent.")
        if compte != profil.get("compte"):
            return repondre("Ce compte Alexa n’est pas associé à ce PC.")
        if demande.get("type") == "LaunchRequest":
            return repondre(ACCUEIL, ouvert=True)
        intention = demande.get("intent") or {}
        nom = intention.get("name")
        if demande.get("type") != "IntentRequest":
            return repondre("Demande non reconnue.")
        if nom in FERMER:
            return repondre("À bientôt.")
        if nom not in NAMES:
            return repondre(ACCUEIL, ouvert=True)
        service = MusicAssistant(profil["adresse"], profil["jeton"])
        service.verifier_serveur(profil["serveur"])
        if profil.get("natif"):
            from sendspin_pc import verifier_sortie
            natif = profil["natif"]
            verifier_sortie(natif)
            message = commande_pc(service, natif["lecteur"], profil["qobuz"], intention,
                                  client_natif=natif["client"])
        else:
            message = commande_pc(service, profil["lecteur"], profil["qobuz"], intention)
        return repondre(message)
    except (Refus, ErreurPC) as erreur:
        return repondre(str(erreur))
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return repondre("Vérifiez la configuration sur le PC.")


def identifier(service):
    lecteurs = [l["player_id"] for l in service("players/all")
                if l.get("provider") == "sendspin" and l.get("available") and l.get("enabled")
                and l.get("type") == "player" and (l.get("device_info") or {}).get("model")
                in ("Web Player", "Web Browser")]
    sources = [p["instance_id"] for p in service("providers", provider_type="music")
               if p.get("domain") == "qobuz" and p.get("available")]
    if len(lecteurs) != 1 or len(sources) != 1:
        raise ErreurPC("Activez un seul lecteur Web sur le PC et une seule source Qobuz disponible.")
    return lecteurs[0], sources[0]


def connecter(adresse, skill):
    if not re.fullmatch(r"amzn1\.ask\.skill\.[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}", skill):
        raise ErreurPC("Vérifiez l’identifiant de Studio Maison.")
    if (dossier_pc() / "lecteur.dpapi").exists() and charger_profil().get("temporaire"):
        raise ErreurPC("Arrêtez la session Alexa avant de changer de profil.")
    serveur = MusicAssistant(adresse).verifier_serveur()
    jeton = autoriser(adresse)
    service = MusicAssistant(adresse, jeton)
    service.verifier_serveur(serveur)
    lecteur, qobuz = identifier(service)
    enregistrer_profil(dict(adresse=adresse, jeton=jeton, skill=skill, lecteur=lecteur,
                             qobuz=qobuz, serveur=serveur))
    print("Lecteur Web et source Qobuz enregistrés pour ce profil Windows.")


def _terminer(processus):
    if processus.poll() is None:
        processus.terminate()
        try:
            processus.wait(timeout=4)
        except subprocess.TimeoutExpired:
            processus.kill()
            processus.wait()


def _verifier_arret():
    if (dossier_pc() / "arreter").exists():
        raise ErreurPC("Arrêt demandé avant la fin du démarrage.")


def _demarrer(cmd, env, motif, delai, titre, rattacher):
    # Ne conserver ni l’URL du tunnel dans les journaux ni les sorties des bibliothèques.
    processus = subprocess.Popen(cmd, cwd=dossier_pc(), env=env, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace",
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    pret = threading.Event()
    valeurs = []

    def lire():
        for ligne in processus.stdout:
            m = re.search(motif, ligne, re.IGNORECASE)
            if m and not valeurs:
                valeurs.append(m[1])
                pret.set()
        pret.set()

    try:
        rattacher(processus)
        threading.Thread(target=lire, daemon=True).start()
        limite = time.monotonic() + delai
        while time.monotonic() < limite and not pret.wait(0.5):
            _verifier_arret()
        if not valeurs or processus.poll() is not None:
            raise ErreurPC(f"Impossible de démarrer {titre}.")
        return processus, valeurs[0]
    except BaseException:
        _terminer(processus)
        raise


def verifier_route(url):
    # Une sonde sans signature doit atteindre le relais et y être rejetée.
    demande = Request(url, data=b"{}", headers={"Content-Type": "application/json"})
    precedent = None
    for _ in range(45):
        _verifier_arret()
        try:
            with urlopen(demande, timeout=4):
                raise ErreurPC("La route Alexa accepte une requête sans signature.")
        except HTTPError as erreur:
            erreur.close()
            if erreur.code == 400:
                return
            diagnostic = f"HTTP {erreur.code}"
        except (URLError, TimeoutError) as exc:
            raison = getattr(exc, "reason", exc)
            diagnostic = f"{type(raison).__name__} {getattr(raison, 'errno', '')}"
        if diagnostic != precedent:
            print("Attente du tunnel.", diagnostic, flush=True)
            precedent = diagnostic
        time.sleep(2)
    raise ErreurPC("La route HTTPS du relais ne répond pas.")


def _surveiller_tunnel(pont, relais, url, limite, supervision):
    arret = dossier_pc() / "arreter"
    prochain = time.monotonic() + 60
    echecs = 0
    while (limite is None or time.monotonic() < limite) and not arret.exists():
        if pont.poll() is not None or relais.poll() is not None:
            raise ErreurPC("Connexion du relais interrompue.")
        if supervision:
            supervision.surveiller_audio()
            if time.monotonic() >= prochain:
                # Vérifier le trajet public complet sans simuler une commande de lecture.
                prochain = time.monotonic() + 60
                try:
                    demande = Request(url, data=b"{}", headers={"Content-Type": "application/json"})
                    with urlopen(demande, timeout=6):
                        raise ErreurPC("La route Alexa accepte une requête sans signature.")
                except HTTPError as exc:
                    exc.close()
                    echecs = 0 if exc.code == 400 else echecs + 1
                except (URLError, OSError):
                    echecs += 1
                if echecs >= 3:
                    raise ErreurPC("Le tunnel ne répond plus.")
        time.sleep(1)


def session(profil, duree, rattacher, supervision=None):
    programmes = runtime_alexa() / "pc"
    node = node_pc()
    tunnel = programmes / "cloudflared.exe"
    if not node or not tunnel.is_file():
        raise ErreurPC("Node.js ou cloudflared est absent. Consultez ALEXA.md.")
    if profil.get("temporaire"):
        restaurer(profil)
    if not supervision:
        service = MusicAssistant(profil["adresse"], profil["jeton"])
        service.verifier_serveur(profil["serveur"])
        lecteur = service("players/get", player_id=profil["lecteur"])
        if not lecteur or not lecteur.get("available") or lecteur.get("provider") != "sendspin":
            raise ErreurPC("Ouvrez Music Assistant dans le navigateur du PC associé.")
    if not profil.get("compte"):
        associer(profil)
    route = secrets.token_hex(24)
    interprete = Path(sys.executable)
    if interprete.name.lower() == "pythonw.exe":
        interprete = interprete.with_name("python.exe")
    env = dict(os.environ, STUDIO_SKILL=profil["skill"], STUDIO_PYTHON=str(interprete),
               STUDIO_SCRIPT=str(Path(__file__).resolve()), STUDIO_ROUTE=route,
               NODE_PATH=str(programmes / "node_modules"), PYTHONIOENCODING="utf-8")
    relais, port = _demarrer([node, str(Path(__file__).with_name("relais_pc.js").resolve())],
                             env, r"^READY ([0-9]+)$", 12, "le relais local", rattacher)
    pont = None
    try:
        local = "http://127.0.0.1:" + port
        chemin = "/alexa/" + route
        verifier_route(local + chemin)
        print("Le relais local rejette les demandes non signées.", flush=True)
        pont, base = _demarrer([str(tunnel), "tunnel", "--no-autoupdate", "--protocol", "http2",
                                 "--metrics", "127.0.0.1:0", "--url", local],
                                None, r"(https://[a-z0-9-]+\.trycloudflare\.com)\b", 35, "Cloudflare", rattacher)
        # L'annonce du nom précède l'enregistrement DNS. Éviter la mise en cache d'un refus initial.
        for _ in range(8):
            _verifier_arret()
            time.sleep(1)
        verifier_route(base + chemin)
        _verifier_arret()
        print("Tunnel vérifié. Association à la console de développement…", flush=True)
        profil["temporaire"] = {"uri": base + chemin, "sslCertificateType": "Wildcard"}
        enregistrer_profil(profil)
        changer_service(profil, profil["temporaire"])
        if supervision:
            limite = None
            supervision.connecte()
        else:
            limite = time.monotonic() + duree * 60
            fin = time.strftime("%H h %M", time.localtime(time.time() + duree * 60))
            print(f"Studio Maison connecté jusqu’à {fin}. Dites « ouvre studio maison » dans Test.", flush=True)
        _surveiller_tunnel(pont, relais, base + chemin, limite, supervision)
    finally:
        if pont:
            _terminer(pont)
        _terminer(relais)
        restaurer(profil)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--connecter", nargs=2, metavar=("IP", "SKILL_ID"))
    mode.add_argument("--requete", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--arreter", action="store_true", help="arrêter la session et restaurer le service précédent")
    mode.add_argument("--automatique", action="store_true", help="reconnecter sans limite de durée")
    mode.add_argument("--associer-lecteur", action="store_true", help="associer le lecteur Sendspin autonome")
    mode.add_argument("--minutes", type=int, help="mode Web à durée limitée, de 1 à 240 minutes")
    parser.add_argument("--sortie", help="sortie DirectSound pour --associer-lecteur")
    options = parser.parse_args()
    if options.requete:
        print(json.dumps(traiter(json.loads(sys.stdin.buffer.read(32768)))))
        return
    if options.minutes is not None and not 1 <= options.minutes <= 240:
        parser.error("Durée attendue de 1 à 240 minutes.")
    if options.sortie and (not options.associer_lecteur or not options.sortie.startswith("portaudio:directsound:")):
        parser.error("Spécifiez une sortie DirectSound lors de l’association.")
    if os.name != "nt":
        raise ErreurPC("Ce lanceur nécessite Windows.")
    import msvcrt
    racine = dossier_pc()
    arret = racine / "arreter"
    with (racine / "session.lock").open("a+b") as verrou:
        try:
            msvcrt.locking(verrou.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            if options.arreter:
                arret.touch()
                print("Arrêt demandé. Restauration du service Amazon en cours.")
                return
            raise ErreurPC("Une session est déjà active sur ce PC.")
        arret.unlink(missing_ok=True)
        if options.arreter:
            restaurer(charger_profil())
            print("Aucune session en cours.")
        elif options.connecter:
            connecter(*options.connecter)
        else:
            from processus_pc import groupe_processus
            profil = charger_profil()
            with groupe_processus() as rattacher:
                if options.associer_lecteur:
                    from sendspin_pc import SORTIE, associer_lecteur
                    associer_lecteur(profil, options.sortie or SORTIE, rattacher)
                    print("Lecteur Sendspin autonome associé.")
                elif options.automatique or (profil.get("natif") and options.minutes is None):
                    from surveillance_pc import Surveillance
                    Surveillance(profil, rattacher).executer(session)
                elif profil.get("natif"):
                    raise ErreurPC("Ce profil utilise le lecteur autonome. Lancez sans --minutes.")
                else:
                    session(profil, options.minutes or 120, rattacher)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Session terminée.")
    except ErreurPC as exc:
        sys.exit(str(exc))
    except (OSError, KeyError, TypeError, IndexError, ValueError):
        sys.exit("Configuration du lecteur indisponible. Consultez ALEXA.md.")
