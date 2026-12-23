"""Lecteur autonome Windows. Identité, appairage et sortie propres à ce PC."""
import hashlib
import subprocess
import time

from connexion_pc import ErreurPC, MusicAssistant, dossier_pc, enregistrer_profil, runtime_alexa


SORTIE = "portaudio:directsound:Speakers (Realtek(R) Audio)"
EMPREINTE = "1f3f7baeda2c654c9e5ac17ed3f93dd1ff5d49617d36cc1d288d5d20014e52b1"
CONFIG = "# Studio Maison - sortie locale uniquement."
SILENCIEUX = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _programme():
    exe = runtime_alexa() / "sendspin" / "sendspin-cli.exe"
    if not exe.is_file() or hashlib.sha256(exe.read_bytes()).hexdigest() != EMPREINTE:
        raise ErreurPC("Vérifiez l’installation du lecteur Sendspin.")
    return exe


def _dossier_lecteur():
    return dossier_pc().parent / "sendspin"


def _controle(*arguments):
    exe = _programme()
    try:
        return subprocess.check_output(
            [str(exe), *arguments, "--control-socket", "studio.sock"], cwd=_dossier_lecteur(),
            timeout=4, encoding="utf-8", errors="replace", stderr=subprocess.DEVNULL,
            creationflags=SILENCIEUX)
    except (OSError, subprocess.SubprocessError):
        raise ErreurPC("Lecteur Sendspin indisponible.") from None


def etat():
    return dict(l.split("=", 1) for l in _controle("status-kv").splitlines() if "=" in l)


def verifier_sortie(natif):
    s = etat()
    if (s.get("connected") != "1" or s.get("trust") != "paired" or s.get("paired_servers") != "1"
            or s.get("server_id") != natif["serveur"] or s.get("client_id") != natif["client"]
            or s.get("output") != natif["sortie"] or s.get("input_streaming") != "0"):
        raise ErreurPC("Vérifiez le lecteur, son appairage et la sortie audio.")
    return s


def demarrer(adresse, sortie, rattacher):
    exe = _programme()
    racine = _dossier_lecteur()
    racine.mkdir(exist_ok=True)
    config = racine / "lecteur.conf"
    if not config.exists():
        config.write_text(CONFIG, encoding="ascii")
    if config.read_text(encoding="utf-8").strip() != CONFIG:
        raise ErreurPC("La configuration locale du lecteur a changé.")
    (racine / "etat").mkdir(exist_ok=True)
    commande = [str(exe), "--config", config.name, "--name", "Studio Maison PC",
                "--output", sortie, "--server", adresse + ":8927", "--state-dir", "etat",
                "--control-socket", "studio.sock", "--pidfile", "studio.pid", "--log-level", "none"]
    processus = subprocess.Popen(commande, cwd=racine, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 creationflags=SILENCIEUX)
    try:
        rattacher(processus)
    except BaseException:
        processus.terminate()
        processus.wait(timeout=5)
        raise
    return processus


def _player(service, client):
    candidats = [p for p in service("players/all", return_disabled=True, return_unavailable=True)
                  if p.get("provider") == "sendspin" and p.get("type") == "player"
                  and (p.get("device_info") or {}).get("model") == "sendspin-cli"
                  and (p["device_info"].get("identifiers") or {}).get("uuid") == client]
    if len(candidats) != 1:
        raise ErreurPC("Lecteur Sendspin absent ou ambigu.")
    return candidats[0]


def _appairer(service, lecteur, identite):
    # Le code dynamique circule uniquement entre le lecteur local et le serveur vérifié.
    etape = service("config/players/setup", player_id=lecteur)
    for _ in range(12):
        if etape.get("type") == "form" and etape.get("step_id") == "enter_dynamic_pin":
            s = etat()
            code = s.get("pairing_code", "")
            if (s.get("client_id") != identite["client"] or s.get("pairing_server_id") != identite["serveur"]
                    or s.get("server_id") != identite["serveur"]
                    or not code.isdecimal() or len(code) != 6):
                raise ErreurPC("Demande d’appairage inattendue.")
            service("config/flows/submit", flow_id=etape["flow_id"], values={"pairing_pin": code})
            # La transaction peut déjà avoir disparu côté MA. Vérifier les deux appareils.
            return
        if etape.get("type") != "progress":
            break
        time.sleep(0.5)
        etape = service("config/flows/get", flow_id=etape["flow_id"])
    raise ErreurPC("Appairage Sendspin non confirmé.")


def associer_lecteur(profil, sortie, rattacher):
    if profil.get("temporaire"):
        raise ErreurPC("Arrêtez le relais avant d’associer le lecteur autonome.")
    service = MusicAssistant(profil["adresse"], profil["jeton"], 60)
    service.verifier_serveur(profil["serveur"])
    processus = demarrer(profil["adresse"], sortie, rattacher)
    for _ in range(40):
        time.sleep(0.5)
        if processus.poll() is not None:
            raise ErreurPC("Vérifiez la sortie audio et l’absence d’un autre lecteur Studio Maison.")
        try:
            s = etat()
            if s.get("connected") == "1" and s.get("client_id") and s.get("server_id"):
                lecteur = _player(service, s["client_id"])
                break
        except ErreurPC:
            continue
    else:
        raise ErreurPC("Lecteur Sendspin introuvable dans Music Assistant.")
    if s.get("output") != sortie or s.get("input_streaming") != "0":
        raise ErreurPC("Sortie audio inattendue.")
    if int(s["player_volume"]) > 5:
        _controle("player-vol", "4")
    identite = {"client": s["client_id"], "serveur": s["server_id"],
                "lecteur": lecteur["player_id"], "sortie": sortie}
    if s["trust"] == "unpaired" and s.get("paired_servers") == "0":
        _appairer(service, lecteur["player_id"], identite)
    for _ in range(20):
        time.sleep(0.5)
        try:
            statut = verifier_sortie(identite)
            lecteur = _player(service, identite["client"])
            if (lecteur["player_id"] == identite["lecteur"] and lecteur.get("available")
                    and not lecteur.get("needs_setup") and int(statut["player_volume"]) <= 5):
                nouveau = dict(profil, natif=identite)
                sorties = profil.get("sorties_100")
                if profil.get("natif") != identite and isinstance(sorties, list) and "pc" in sorties:
                    # La clé « pc » seule n'identifie pas une nouvelle sortie audio.
                    nouveau["sorties_100"] = [cle for cle in sorties if cle != "pc"]
                    if "pieces" in profil:
                        nouveau["pieces"] = {
                            z: dict(p, plafond=min(5, p["plafond"])) if p["cle"] == "pc" else p
                            for z, p in profil["pieces"].items()
                        }
                enregistrer_profil(nouveau)
                return
        except ErreurPC:
            continue
    raise ErreurPC("Vérifiez l’appairage Sendspin et le niveau du lecteur.")
