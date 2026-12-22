"""Gérer exclusivement le point d'entrée de Studio Maison en développement."""
import hashlib
import json
import re
import secrets
import subprocess
import time

from connexion_pc import ErreurPC, dossier_pc, enregistrer_profil, node_pc, script_ask
from preuve_alexa import creation_locale


PROFIL_ASK = "studio-maison"


def ask(skill, action, *options):
    racine = dossier_pc()
    cli = script_ask()
    node = node_pc()
    if not node or not cli.is_file():
        raise ErreurPC("Installez Node.js et ASK CLI selon ALEXA.md.")
    arguments = [node, str(cli), "smapi", action]
    sans_skill = {"get-vendor-list", "list-skills-for-vendor", "create-skill-for-vendor"}
    if action not in sans_skill:
        if not skill:
            raise ErreurPC("Indiquez la skill à utiliser.")
        arguments.extend(["--skill-id", skill])
    arguments.extend(["--profile", PROFIL_ASK])
    if action not in sans_skill and action != "get-skill-status":
        arguments.extend(["--stage", "development"])
    try:
        resultat = subprocess.run([*arguments, *options], cwd=racine, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  timeout=40, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(resultat.stdout) if resultat.stdout.strip() else {}
    except subprocess.CalledProcessError as e:
        erreur = (e.stderr or b"") + (e.stdout or b"")
        # Le CLI peut inclure des données du compte dans son diagnostic.
        code = re.search(rb'(?:statusCode"|HTTP|status code)\s*:?\s*([45]\d\d)\b', erreur, re.I)
        resume = " HTTP " + code[1].decode("ascii") if code else ""
        incident = ErreurPC(f"Échec Amazon ({action}).{resume} Vérifiez le profil ASK studio-maison.")
        incident.status_code = int(code[1]) if code else None
        incident.endpoint_manquant = bool(incident.status_code == 400 and b"endpoint" in erreur.lower()
                                          and re.search(rb"required|missing", erreur, re.I))
        raise incident from None
    except (OSError, ValueError, subprocess.SubprocessError):
        raise ErreurPC(f"Échec Amazon ({action}). Vérifiez le profil ASK studio-maison.") from None


def manifeste(skill):
    reponse = ask(skill, "get-skill-manifest", "--full-response")
    contenu = reponse["body"]["manifest"]
    nom = contenu["publishingInformation"]["locales"]["fr-FR"]["name"]
    if nom != "Studio Maison" or contenu["apis"]["custom"].get("regions"):
        raise ErreurPC("Seule la skill Studio Maison fr-FR avec un point d’entrée unique est acceptée.")
    etag = reponse["headers"].get("etag")
    if not isinstance(etag, str) or etag.strip() in ("", "*"):
        raise ErreurPC("Impossible de vérifier la version du manifeste Alexa.")
    return contenu, etag


def _simuler_ouverture(skill):
    """Tester le trajet du simulateur sans envoyer de commande de lecture."""
    demande = ask(skill, "simulate-skill", "--input-content", "ouvre studio maison",
                  "--device-locale", "fr-FR", "--session-mode", "FORCE_NEW_SESSION")
    for _ in range(3):
        reponse = ask(skill, "get-skill-simulation", "--simulation-id", demande["id"])
        if reponse["status"] != "IN_PROGRESS":
            break
    if reponse["status"] != "SUCCESSFUL":
        raise ErreurPC("Activez le mode Development dans Test pour associer le compte.")
    invocations = reponse["result"]["skillExecutionInfo"]["invocations"]
    systeme = invocations[0]["invocationRequest"]["body"]["context"]["System"] if invocations else {}
    utilisateur = systeme.get("user", {}).get("userId", "")
    if systeme.get("application", {}).get("applicationId") != skill or not utilisateur.startswith("amzn1.ask.account."):
        raise ErreurPC("Le simulateur n’a pas confirmé le compte de cette skill.")
    return invocations[0], hashlib.sha256(utilisateur.encode("utf-8")).hexdigest()


def verifier_routage(profil):
    """Une mise à jour du manifeste peut précéder celle du simulateur de plusieurs minutes."""
    # La sonde de démarrage ne doit pas suspendre la musique ni être associée
    # comme Echo. Les sessions utilisateur ordinaires restent disponibles.
    marque = dossier_pc() / ("sonde-" + secrets.token_hex(8) + ".active")
    marque.touch(exist_ok=False)
    try:
        invocation, compte = _simuler_ouverture(profil["skill"])
    finally:
        marque.unlink(missing_ok=True)
    cible = invocation["invocationRequest"].get("endpoint")
    corps = (invocation.get("invocationResponse") or {}).get("body") or {}
    accueil = corps.get("response", {}).get("outputSpeech", {}).get("text", "")
    return (compte == profil["compte"] and cible == profil["temporaire"]["uri"]
            and accueil.startswith("Studio Maison est prêt."))


def sonde_en_cours():
    try:
        return any(0 <= time.time() - f.stat().st_mtime < 180 for f in dossier_pc().glob("sonde-*.active"))
    except OSError:
        return True


def associer(profil):
    """Seul le simulateur du profil ASK authentifié peut déterminer l’utilisateur associé."""
    skill = profil["skill"]
    contenu, _ = manifeste(skill)
    api = contenu["apis"]["custom"]
    origine = api.get("endpoint")
    if creation_locale(skill) and ("endpoint" not in api or (
            "origine" in profil and profil["origine"] is None
            and profil.get("temporaire") and profil["temporaire"] == origine)):
        if set(contenu["apis"]) != {"custom"} or set(contenu["publishingInformation"]["locales"]) != {"fr-FR"}:
            raise ErreurPC("Vérifiez les langues et les services du brouillon.")
        # Pas d’ARN tiers. Relier d’abord le tunnel vérifié, puis le compte
        # du simulateur authentifié. Aucune commande entrante ne peut enrôler un compte.
        profil["origine"] = None
        return
    if not isinstance(origine, dict):
        raise ErreurPC("Aucune destination initiale vérifiable pour cette skill.")
    if not origine.get("uri", "").endswith(":function:ReflectorTemplateSkill"):
        raise ErreurPC("Le service de démonstration Amazon est absent. Aucun remplacement automatique.")
    _, profil["compte"] = _simuler_ouverture(skill)
    profil["origine"] = origine
    enregistrer_profil(profil)


def associer_apres_liaison(profil):
    """Le manifeste vide d’origine et la preuve locale sont tous deux requis."""
    skill = profil["skill"]
    if (profil.get("compte") or "origine" not in profil or profil["origine"] is not None
            or not creation_locale(skill) or not profil.get("temporaire")):
        raise ErreurPC("Vérifiez la création et la liaison de la skill sur ce PC.")
    doc, _ = manifeste(skill)
    if doc["apis"]["custom"].get("endpoint") != profil["temporaire"]:
        raise ErreurPC("La destination de la skill a changé pendant la liaison.")
    ask(skill, "set-skill-enablement", "--full-response")
    if ask(skill, "get-skill-enablement-status", "--full-response").get("statusCode") not in (200, 204):
        raise ErreurPC("Activation des tests non confirmée par Amazon.")
    for _ in range(22):
        if (dossier_pc() / "arreter").exists():
            raise ErreurPC("Association interrompue.")
        try:
            invocation, compte = _simuler_ouverture(skill)
        except ErreurPC:
            invocation = {}
        requete = invocation.get("invocationRequest", {})
        if (requete.get("endpoint") == profil["temporaire"]["uri"]
                and requete.get("body", {}).get("request", {}).get("type") == "LaunchRequest"):
            doc, _ = manifeste(skill)
            if doc["apis"]["custom"].get("endpoint") != profil["temporaire"]:
                raise ErreurPC("La destination Alexa a changé. Vérifiez le foyer.")
            enregistrer_profil(dict(profil, compte=compte))
            profil["compte"] = compte
            return
        for _ in range(5):
            if (dossier_pc() / "arreter").exists():
                raise ErreurPC("Association interrompue.")
            time.sleep(1)
    raise ErreurPC("Amazon n’a pas confirmé le compte du foyer et sa destination.")


def changer_service(profil, cible):
    """Ne toucher ni aux autres paramètres du manifeste ni à un autre service."""
    skill = profil["skill"]
    contenu, etag = manifeste(skill)
    api = contenu["apis"]["custom"]
    actuel = api.get("endpoint")
    if ("origine" not in profil or (profil["origine"] is None and not creation_locale(skill))
            or (actuel is None and ("endpoint" in api or profil["origine"] is not None))
            or (cible is None and profil["origine"] is not None)):
        raise ErreurPC("Le service initial de cette skill n’est pas vérifiable.")
    if actuel == cible:
        return
    if actuel not in (profil["origine"], profil.get("temporaire")):
        raise ErreurPC("La destination Alexa a changé ailleurs. Aucune modification.")
    if cible is None:
        api.pop("endpoint", None)
    else:
        api["endpoint"] = cible
    # ASK CLI accepte un fichier local. L’URL transitoire ne figure pas dans les arguments.
    fichier = dossier_pc() / "manifeste-session.json"
    try:
        # Dans ASK CLI 2.30.7, --manifest est le corps complet SkillManifestEnvelope.
        fichier.write_text(json.dumps({"manifest": contenu}), encoding="utf-8")
        ask(skill, "update-skill-manifest", "--if-match", etag, "--manifest", "file:" + fichier.name,
            "--full-response")
    finally:
        fichier.unlink(missing_ok=True)
    for _ in range(5):
        recu, _ = manifeste(skill)
        if recu["apis"]["custom"].get("endpoint") == cible:
            return
        time.sleep(2)
    raise ErreurPC("Amazon n’a pas confirmé la nouvelle destination de développement.")


def restaurer(profil):
    if profil.get("temporaire"):
        changer_service(profil, profil["origine"])
        profil.pop("temporaire")
        enregistrer_profil(profil)
