"""Assistant ASK de Studio Maison. Une demande et une réponse JSON par exécution."""
import json
from pathlib import Path
import re
import sys
import time

from connexion_pc import ErreurPC
from console_pc import PROFIL_ASK, ask, manifeste


MODELE = Path(__file__).resolve().with_name("fr-FR.json")
SKILL = re.compile(r"amzn1\.ask\.skill\.[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}")
CREATION = ("Dans la console, créez Studio Maison en French (FR), Music & Audio, Custom, "
            "Provision your own, Start from Scratch. Revenez ici et cliquez sur Configurer.")


def reponse(message, *, ok=True, autorise=True, skill="", console=False):
    return dict(ok=ok, message=message, autorise=autorise, skill=skill, console=console)


def profil_present():
    chemin = Path.home() / ".ask" / "cli_config"
    try:
        profils = json.loads(chemin.read_bytes())["profiles"]
        return isinstance(profils, dict) and isinstance(profils.get(PROFIL_ASK), dict)
    except (OSError, KeyError, TypeError, ValueError):
        return False


def retrouver():
    """Ne conclure à l'absence de skill qu'après une liste complète."""
    resultat = set()
    options = ["--max-results", "50"]
    pages = set()
    for _ in range(10):
        page = ask(None, "list-skills-for-vendor", *options)
        if not isinstance(page.get("skills"), list):
            raise ErreurPC("Liste incomplète.")
        for ligne in page["skills"]:
            noms = ligne.get("nameByLocale") or {}
            if not any(n.strip().casefold() == "studio maison" for n in noms.values()):
                continue
            identifiant = ligne.get("skillId")
            if (ligne.get("stage") != "development" or noms.get("fr-FR") != "Studio Maison"
                    or ligne.get("apis") != ["custom"] or not SKILL.fullmatch(identifiant or "")):
                return None
            resultat.add(identifiant)
        suite = page.get("nextToken")
        if not suite and not page.get("isTruncated"):
            return resultat
        if not isinstance(suite, str) or not suite or suite in pages:
            break
        pages.add(suite)
        options = ["--next-token", suite]
    raise ErreurPC("Pagination incomplète.")


def _normaliser(modele):
    """Amazon peut réordonner les intentions ou omettre les listes vides."""
    langue = modele["languageModel"]
    if modele.get("dialog") or modele.get("prompts") or langue.get("types") or langue.get("modelConfiguration"):
        return None
    noms = {}
    for intention in langue["intents"]:
        nom = intention["name"]
        if nom in noms:
            raise ValueError("Intention en double.")
        champs = []
        for champ in intention.get("slots") or []:
            champs.append({k: v for k, v in champ.items() if not (k == "samples" and v == [])})
        noms[nom] = (sorted(intention.get("samples") or []), champs)
    return langue["invocationName"], noms


def _vierge(modele):
    # Un modèle personnalisé portant le même nom doit rester intact.
    if not modele or modele[0] != "change me" or not modele[1]:
        return False
    salutations = {"bonjour", "salut", "coucou", "me dire bonjour", "hello", "how are you",
                   "say hi world", "say hi", "hi", "say hello world", "say hello"}
    integrees = {"AMAZON." + nom + "Intent" for nom in ("Help", "Cancel", "Stop", "NavigateHome", "Fallback")}
    for nom, (exemples, champs) in modele[1].items():
        if champs or (nom not in integrees and nom != "HelloWorldIntent"):
            return False
        if exemples and (nom != "HelloWorldIntent" or not set(exemples) <= salutations):
            return False
    return True


def _modele_distant(skill):
    distant = ask(skill, "get-interaction-model", "--locale", "fr-FR", "--full-response")
    return _normaliser(distant["body"]["interactionModel"]), distant["headers"].get("etag")


def _service_initial(skill):
    doc, _ = manifeste(skill)
    api = doc["apis"]
    if set(api) != {"custom"} or set(doc["publishingInformation"]["locales"]) != {"fr-FR"}:
        return False
    uri = api["custom"]["endpoint"]["uri"]
    return bool(re.fullmatch(r"arn:aws:lambda:[a-z0-9-]+:[0-9]{12}:function:ReflectorTemplateSkill", uri))


def _essai_modele(skill):
    # En l'absence de statut de compilation récent, vérifier un exemple sans
    # exécuter le service de la skill. Les réponses d’Amazon ne sont pas archivées.
    essai = ask(skill, "profile-nlu", "--locale", "fr-FR", "--utterance",
                "continue la lecture dans la cuisine", "--full-response")
    choix = (essai.get("body") or {}).get("selectedIntent") or {}
    return choix.get("name") == "ReprendreCuisine"


def configurer(skill):
    if not _service_initial(skill):
        return reponse("Destination personnalisée, tunnel actif ou plusieurs langues. "
                       "Vérifiez la skill dans la console avant de poursuivre.", ok=False, skill=skill)
    local = _normaliser(json.loads(MODELE.read_bytes())["interactionModel"])
    distant, etag = _modele_distant(skill)
    if not local or local[0] != "studio maison":
        raise ValueError("Modèle du kit invalide.")
    if distant != local:
        if not _vierge(distant) or not etag:
            return reponse("Ce modèle ne correspond pas au brouillon vierge d’Amazon. "
                           "Aucun remplacement. Vérifiez le JSON dans la console.", ok=False, skill=skill)
        # Le CLI attend l’enveloppe complète. If-Match protège une modification concurrente.
        ask(skill, "set-interaction-model", "--locale", "fr-FR", "--interaction-model",
            "file:" + str(MODELE), "--if-match", etag, "--full-response")
    limite = time.monotonic() + 90
    while True:
        etat = ask(skill, "get-skill-status", "--resource", "interactionModel", "--full-response").get("body") or {}
        version = etat.get("interactionModel", {}).get("fr-FR", {})
        statut = version.get("lastUpdateRequest", {}).get("status")
        if statut == "FAILED":
            return reponse("Amazon signale un échec de compilation. Consultez Build History.",
                           ok=False, skill=skill)
        if (statut == "SUCCEEDED" or (not statut and _essai_modele(skill))) and _modele_distant(skill)[0] == local:
            if not _service_initial(skill):
                return reponse("La destination a changé. Activation annulée.", ok=False, skill=skill)
            ask(skill, "set-skill-enablement", "--full-response")
            etat_test = ask(skill, "get-skill-enablement-status", "--full-response")
            if etat_test.get("statusCode") in (200, 204):
                return reponse("Modèle français compilé et tests de développement activés.", skill=skill)
            return reponse("Vérifiez le mode Development dans Test.", ok=False, skill=skill)
        if time.monotonic() >= limite:
            return reponse("Compilation non confirmée. Attendez la fin dans Build History, "
                           "puis cliquez à nouveau sur Configurer.", ok=False, skill=skill)
        time.sleep(4)


def executer(demande):
    action = demande.get("action") if isinstance(demande, dict) else None
    if action not in ("etat", "creer", "configurer"):
        return reponse("Action Alexa inconnue.", ok=False, autorise=False)
    if not profil_present():
        return reponse("Connectez le compte Amazon développeur à Studio Maison.",
                       ok=action == "etat", autorise=False)
    skill = demande.get("skill", "") if action == "configurer" else ""
    if not isinstance(skill, str) or (skill and not SKILL.fullmatch(skill)):
        return reponse("Vérifiez le Skill ID fourni par Amazon.", ok=False)
    try:
        if not skill:
            choix = retrouver()
            if choix is None or len(choix) > 1:
                return reponse("Plusieurs versions ou skills homonymes. Indiquez le Skill ID du "
                               "brouillon français à configurer.", ok=False)
            if not choix:
                # La console attribue le service officiel du modèle. SMAPI ne fournit
                # pas d’ARN de démonstration public à réutiliser entre comptes.
                if action == "creer":
                    return reponse(CREATION, console=True)
                return reponse("Aucun brouillon Studio Maison trouvé. Choisissez Créer.",
                               ok=action == "etat")
            skill, = choix
        if action == "configurer":
            return configurer(skill)
        return reponse("Studio Maison existe déjà en français. Vous pouvez la configurer.", skill=skill)
    except (ErreurPC, KeyError, AttributeError, IndexError, OSError, TypeError, ValueError):
        return reponse("Vérification Alexa impossible. Contrôlez la connexion Amazon, le Skill ID "
                       "et la compilation du brouillon français.", ok=False, skill=skill)


def main():
    try:
        demande = sys.stdin.buffer.read(8193)
        if len(demande) > 8192:
            raise ValueError("Demande trop longue.")
        resultat = executer(json.loads(demande))
    except (ValueError, RecursionError, OSError):
        resultat = reponse("Demande Alexa invalide.", ok=False, autorise=False)
    sys.stdout.buffer.write((json.dumps(resultat, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
