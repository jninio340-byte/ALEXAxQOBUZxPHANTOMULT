"""Assistant ASK de Studio Maison. Une demande et une réponse JSON par exécution."""
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import time

from connexion_pc import ErreurPC, dossier_pc, enregistrer_profil
from console_pc import PROFIL_ASK, ask, manifeste
from lambda_function import Refus
from modele_pieces import MODELE, dialogue_musical, generer
from pieces_pc import resume_pieces
from raccourcis_pc import selectionner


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
        if (not isinstance(page.get("skills"), list)
                or type(page.get("isTruncated", False)) is not bool):
            raise ErreurPC("Liste incomplète.")
        for ligne in page["skills"]:
            noms = ligne.get("nameByLocale") or {}
            if not isinstance(noms, dict) or not noms or not all(isinstance(n, str) and n.strip() for n in noms.values()):
                raise ErreurPC("Liste incomplète.")
            if not any(" ".join(n.split()).casefold() == "studio maison" for n in noms.values()):
                continue
            identifiant = ligne.get("skillId")
            if (ligne.get("stage") != "development" or noms != {"fr-FR": "Studio Maison"}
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
    if (set(modele) - {"languageModel", "dialog", "prompts"}
            or set(langue) - {"invocationName", "intents", "types", "modelConfiguration"}
            or langue.get("modelConfiguration")):
        return None
    dialogue = None
    if modele.get("dialog") or modele.get("prompts"):
        dialogue = dialogue_musical()
        if any(modele.get(cle) != valeur for cle, valeur in dialogue.items()):
            return None
    types = langue.get("types") or []
    valeurs = []
    if types:
        # Conserver les identifiants ET les valeurs dans l’empreinte. Une pièce
        # ajoutée dans la console ne doit jamais passer pour le modèle du kit.
        if (not isinstance(types, list) or len(types) != 1
                or set(types[0]) != {"name", "values"} or types[0]["name"] != "STUDIO_PIECE"):
            return None
        for item in types[0]["values"]:
            nom = item["name"]
            if (set(item) != {"name", "id"} or set(nom) - {"value", "synonyms"}
                    or not isinstance(nom["value"], str) or not isinstance(item["id"], str)):
                return None
            valeurs.append((item["id"], nom["value"], sorted(nom.get("synonyms") or [])))
        if not valeurs:
            return None
    noms = {}
    for intention in langue["intents"]:
        if set(intention) - {"name", "samples", "slots"}:
            return None
        nom = intention["name"]
        if nom in noms:
            raise ValueError("Intention en double.")
        champs = []
        for champ in intention.get("slots") or []:
            normalise = {k: v for k, v in champ.items() if not (k == "samples" and v == [])}
            if "samples" in normalise:
                normalise["samples"] = sorted(normalise["samples"])
            champs.append(normalise)
        noms[nom] = (sorted(intention.get("samples") or []), sorted(champs, key=lambda c: c["name"]))
    # Les modèles 1.2 sans type personnalisé conservent leur ancienne empreinte.
    base = langue["invocationName"], noms
    if valeurs:
        base = (*base, sorted(valeurs))
    return (*base, dialogue) if dialogue else base


def _vierge(modele):
    # Un modèle personnalisé portant le même nom doit rester intact.
    if not modele or len(modele) != 2 or modele[0] != "change me" or not modele[1]:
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


def service_compatible(skill, doc):
    api = doc["apis"]
    if (set(api) != {"custom"} or set(doc["publishingInformation"]["locales"]) != {"fr-FR"}
            or not isinstance(api["custom"], dict) or api["custom"].get("regions")):
        return False
    if "endpoint" not in api["custom"]:
        # Une absence d’URL ne prouve pas, à elle seule, que ce brouillon est géré.
        from preuve_alexa import creation_locale
        return creation_locale(skill)
    uri = api["custom"]["endpoint"]["uri"]
    return bool(re.fullmatch(r"arn:aws:lambda:[a-z0-9-]+:[0-9]{12}:function:ReflectorTemplateSkill", uri))


def _service_initial(skill):
    doc, _ = manifeste(skill)
    return service_compatible(skill, doc)


def _essai_modele(skill, essai):
    # En l'absence de statut de compilation récent, vérifier un exemple sans
    # exécuter le service de la skill. Les réponses d’Amazon ne sont pas archivées.
    phrase, attendu = essai
    resultat = ask(skill, "profile-nlu", "--locale", "fr-FR", "--utterance", phrase, "--full-response")
    choix = (resultat.get("body") or {}).get("selectedIntent") or {}
    return choix.get("name") == attendu


def configurer(skill, reparer=False):
    if not _service_initial(skill):
        return reponse("Destination personnalisée, tunnel actif ou plusieurs langues. "
                       "Vérifiez la skill dans la console avant de poursuivre.", ok=False, skill=skill)
    local = _normaliser(json.loads(MODELE.read_bytes())["interactionModel"])
    distant, etag = _modele_distant(skill)
    if not local or local[0] != "studio maison":
        raise ValueError("Modèle du kit invalide.")
    relancer = reparer and distant == local and _statut_compilation(skill) == "FAILED"
    if distant != local or relancer:
        if ((not relancer and not _vierge(distant)) or not isinstance(etag, str)
                or etag.strip() in ("", "*")):
            return reponse("Ce modèle ne correspond pas au brouillon vierge d’Amazon. "
                           "Aucun remplacement. Vérifiez le JSON dans la console.", ok=False, skill=skill)
        # Le CLI attend l’enveloppe complète. If-Match protège une modification concurrente.
        ask(skill, "set-interaction-model", "--locale", "fr-FR", "--interaction-model",
            "file:" + str(MODELE), "--if-match", etag, "--full-response")
    return _confirmer_compilation(skill, local, ("continue la lecture dans la cuisine", "ReprendreCuisine"))


def _statut_compilation(skill):
    etat = ask(skill, "get-skill-status", "--resource", "interactionModel", "--full-response").get("body") or {}
    version = etat.get("interactionModel", {}).get("fr-FR", {})
    return version.get("lastUpdateRequest", {}).get("status") or ""


def _confirmer_compilation(skill, local, essai, statut=None, *, deja_associe=False):
    limite = time.monotonic() + 90
    while True:
        if statut is None:
            statut = _statut_compilation(skill)
        if statut == "FAILED":
            return reponse("Amazon signale un échec de compilation. Consultez Build History.",
                           ok=False, skill=skill)
        if (statut == "SUCCEEDED" or (not statut and _essai_modele(skill, essai))) and _modele_distant(skill)[0] == local:
            if not _service_initial(skill):
                return reponse("La destination a changé. Activation annulée.", ok=False, skill=skill)
            if deja_associe:
                # Ne pas réclamer une nouvelle activation pour un brouillon déjà
                # actif. La lecture doit être confirmée par le compte Amazon.
                try:
                    etat = ask(skill, "get-skill-enablement-status", "--full-response")
                except ErreurPC as exc:
                    if getattr(exc, "status_code", None) != 404:
                        raise
                else:
                    if etat.get("statusCode") in (200, 204):
                        return reponse("Modèle français compilé et tests déjà actifs.", skill=skill)
                    return reponse("Vérifiez le mode Development dans Test.", ok=False, skill=skill)
            try:
                ask(skill, "set-skill-enablement", "--full-response")
            except ErreurPC as exc:
                if getattr(exc, "status_code", None) != 400 or not getattr(exc, "endpoint_manquant", False):
                    raise
                doc, _ = manifeste(skill)
                if "endpoint" in doc["apis"]["custom"] or not service_compatible(skill, doc):
                    raise
                return dict(reponse("Modèle compilé. Démarrez le relais pour finaliser l’activation.",
                                    skill=skill), differee=True)
            etat_test = ask(skill, "get-skill-enablement-status", "--full-response")
            if etat_test.get("statusCode") in (200, 204):
                return reponse("Modèle français compilé et tests de développement activés.", skill=skill)
            return reponse("Vérifiez le mode Development dans Test.", ok=False, skill=skill)
        if time.monotonic() >= limite:
            return reponse("Compilation non confirmée. Attendez la fin dans Build History, "
                           "puis cliquez à nouveau sur Configurer.", ok=False, skill=skill)
        time.sleep(4)
        statut = None


def _empreinte(modele):
    contenu = json.dumps(modele, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(contenu.encode()).hexdigest()


def _importer_pieces(skill, modele, etag):
    # Le fichier éphémère ne contient que le modèle vocal et les noms choisis.
    # Fermer le descripteur avant la lecture par ASK sous Windows.
    fichier = NamedTemporaryFile(dir=dossier_pc(), prefix="modele-pieces-", suffix=".json",
                                 mode="w", encoding="utf-8", delete=False)
    chemin = Path(fichier.name)
    try:
        with fichier:
            json.dump(modele, fichier, ensure_ascii=False)
        ask(skill, "set-interaction-model", "--locale", "fr-FR", "--interaction-model",
            "file:" + str(chemin), "--if-match", etag, "--full-response")
    finally:
        chemin.unlink(missing_ok=True)


def _preparer_import(profil, local, distant, etag):
    """Conserver une preuve avant le premier envoi, sans changer les commandes actives."""
    skill = profil["skill"]
    precedent = profil.get("modele_alexa")
    tentative = profil.get("tentative_alexa")
    recu = _empreinte(distant) if distant else None
    confirme = (recu and isinstance(precedent, dict) and precedent.get("skill") == skill
                and precedent.get("empreinte") == recu)
    en_attente = (recu and isinstance(tentative, dict) and tentative.get("skill") == skill
                  and recu in (tentative.get("empreinte"), tentative.get("precedente")))
    origine = _normaliser(json.loads(MODELE.read_bytes())["interactionModel"])
    if (not isinstance(etag, str) or etag.strip() in ("", "*")
            or not (distant == local or confirme or en_attente or _vierge(distant)
                    or (origine and distant == origine))):
        raise Refus("Modèle Amazon personnalisé ou version non vérifiable. Aucun remplacement.")
    preuve = dict(skill=skill, empreinte=_empreinte(local))
    if en_attente and recu != preuve["empreinte"]:
        # Si le nouvel envoi échoue avant réception, Amazon peut garder le brouillon
        # précédent. Ne conserver que son empreinte déjà reconnue, jamais ses données.
        preuve["precedente"] = recu
    enregistrer_profil(dict(profil, tentative_alexa=preuve))
    profil["tentative_alexa"] = preuve


def synchroniser(profil, zones):
    """À la demande du bureau, relais arrêté et verrou exclusif détenu par l’appelant."""
    def echec(message):
        return dict(ok=False, message=message)

    try:
        skill = profil["skill"]
        if not SKILL.fullmatch(skill) or not profil.get("serveur") or profil.get("temporaire"):
            return echec("Vérifiez la skill du foyer et arrêtez le relais avant la synchronisation.")
        autorisees = {p["zone"] for p in resume_pieces(profil)}
        if not isinstance(zones, list) or not all(isinstance(z, str) and z in autorisees for z in zones):
            return echec("Enregistrez les pièces du foyer avant de les synchroniser.")
        raccourcis = selectionner(profil, zones)
        modele = generer(zones, raccourcis)
        local = _normaliser(modele["interactionModel"])
        if not local or local[0] != "studio maison":
            return echec("Le modèle français du kit n’est pas reconnu. Vérifiez l’installation.")
        if not profil_present():
            return echec("Connectez le compte développeur dans Installation → Alexa.")
        if not _service_initial(skill):
            return echec("Le brouillon français de Studio Maison n’est pas reconnu. Vérifiez sa destination.")
        distant, etag = _modele_distant(skill)
        statut = _statut_compilation(skill) if distant == local else None
        if distant != local or statut == "FAILED":
            _preparer_import(profil, local, distant, etag)
            _importer_pieces(skill, modele, etag)
            statut = None
        # Une phrase sans slot du modèle de ce foyer convient aussi en l’absence de cuisine.
        intention = next(i for i in modele["interactionModel"]["languageModel"]["intents"]
                         if i["name"].startswith("Pause"))
        confirmation = _confirmer_compilation(skill, local, (intention["samples"][0], intention["name"]), statut,
                                               deja_associe=bool(profil.get("compte") and profil.get("modele_alexa")))
        if not confirmation["ok"]:
            return echec(confirmation["message"])
        preuve = dict(skill=skill, serveur=profil["serveur"], empreinte=_empreinte(local),
                      version="1.4" if raccourcis else "1.3")
        nouveau = dict(profil, zones_alexa=zones.copy(), modele_alexa=preuve,
                       raccourcis_alexa=raccourcis)
        nouveau.pop("tentative_alexa", None)
        enregistrer_profil(nouveau)
        profil.pop("tentative_alexa", None)
        profil.update(nouveau)
        if confirmation.get("differee"):
            return dict(ok=True, message=confirmation["message"], differee=True, zones_alexa=zones.copy())
        return dict(ok=True, message="Commandes Alexa synchronisées. Redémarrez le relais du foyer.",
                    zones_alexa=zones.copy())
    except Refus as erreur:
        return echec(str(erreur))
    except (ErreurPC, KeyError, AttributeError, IndexError, OSError, TypeError, ValueError, StopIteration):
        return echec("Synchronisation non confirmée. Vérifiez la connexion Amazon et la compilation "
                     "du modèle français, puis réessayez avec les mêmes pièces.")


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
