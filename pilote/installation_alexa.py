"""Installation et retrait des tests de développement, sous le verrou du bureau."""
import json
from pathlib import Path
import re
import secrets
from tempfile import NamedTemporaryFile
import time

import assistant_alexa as assistant
from connexion_pc import ErreurPC, _dpapi, charger_profil, dossier_pc
from console_pc import ask, manifeste
from lambda_function import Refus
from modele_pieces import zones_actives
from preuve_alexa import creation_locale, enregistrer_creation


_ACTIONS = {"installer_alexa", "diagnostic_alexa", "reparer_alexa", "retirer_alexa"}
_ERREURS = (ErreurPC, KeyError, TypeError, ValueError, OSError, AttributeError, IndexError)
_INCONNUE = ("La création précédente n’est pas confirmée. Vérifiez la console Amazon et "
             "relancez l’installation dès que le brouillon est visible. Aucun doublon créé.")
_HOMONYME = ("Plusieurs skills ou une autre version portent le nom Studio Maison. "
             "Vérifiez les brouillons dans la console. Aucun remplacement.")
_PAS_DE_MODELE = object()


def _vendeur():
    reponse = ask(None, "get-vendor-list")
    vendeurs = reponse.get("vendors")
    if not isinstance(vendeurs, list) or len(vendeurs) != 1:
        raise Refus("Utilisez un compte associé à une seule organisation Amazon développeur.")
    vendeur = vendeurs[0]["id"]
    if not isinstance(vendeur, str) or not re.fullmatch(r"[a-zA-Z0-9._-]{1,255}", vendeur):
        raise Refus("Amazon n’a pas confirmé votre organisation développeur.")
    return vendeur


def _instructions(marque):
    return "Installation Studio Maison " + marque + ". Ouvrir la skill en français."


def _demande(vendeur, marque):
    # Un service HTTPS tiers, même provisoire, recevrait les demandes du foyer.
    # Le relais assignera sa propre route après la vérification du serveur.
    return dict(vendorId=vendeur, manifest={
        "manifestVersion": "1.0",
        "publishingInformation": {
            "locales": {"fr-FR": {"name": "Studio Maison", "summary": "Piloter la musique du foyer.",
                                  "description": "Commander les lecteurs Music Assistant du foyer en français.",
                                  "examplePhrases": ["Alexa, ouvre Studio Maison"]}},
            "testingInstructions": _instructions(marque),
        },
        "apis": {"custom": {"interfaces": []}},
    })


def _tentative(vendeur, nouvelle=False):
    fichier = dossier_pc() / "creation-en-cours.dpapi"
    if fichier.exists():
        donnees = json.loads(_dpapi(fichier.read_bytes(), False))
        if (donnees.get("vendeur") != vendeur or
                not re.fullmatch("[a-f0-9]{32}", donnees.get("marque", ""))):
            raise Refus("Une création est en attente pour un autre compte. Vérifiez le profil Amazon.")
        return donnees["marque"]
    if nouvelle:
        marque = secrets.token_hex(16)
        # Écrire avant le POST pour garantir la reprise même si le CLI est interrompu.
        with fichier.open("xb") as flux:
            flux.write(_dpapi(json.dumps(dict(vendeur=vendeur, marque=marque)).encode(), True))
        return marque
    return None


def _terminee():
    (dossier_pc() / "creation-en-cours.dpapi").unlink(missing_ok=True)


def _creer(vendeur):
    if _tentative(vendeur):
        raise Refus(_INCONNUE)
    marque = _tentative(vendeur, nouvelle=True)
    fichier = NamedTemporaryFile(dir=dossier_pc(), prefix="creation-", suffix=".json",
                                 mode="w", encoding="utf-8", delete=False)
    try:
        with fichier:
            json.dump(_demande(vendeur, marque), fichier, ensure_ascii=False)
        resultat = ask(None, "create-skill-for-vendor", "--manifest", "file:" + fichier.name,
                       "--full-response")
    except ErreurPC as exc:
        # En cas de refus explicite il n’y a pas de brouillon à récupérer.
        if getattr(exc, "status_code", None) in (400, 401, 403, 422):
            _terminee()
        raise
    finally:
        Path(fichier.name).unlink(missing_ok=True)
    skill = (resultat.get("body") or {}).get("skillId")
    if (resultat.get("statusCode") not in (201, 202) or not isinstance(skill, str)
            or not assistant.SKILL.fullmatch(skill)):
        raise Refus(_INCONNUE)
    enregistrer_creation(skill, vendeur)
    _terminee()
    return skill


def _attendre_manifeste(skill):
    for essai in range(7):
        try:
            return manifeste(skill)[0]
        except ErreurPC as exc:
            if getattr(exc, "status_code", None) != 404 or essai == 6:
                raise
            time.sleep(2)


def _lire_modele(skill):
    try:
        return assistant._modele_distant(skill)
    except ErreurPC as exc:
        if getattr(exc, "status_code", None) != 404:
            raise
        return _PAS_DE_MODELE, None


def _active(skill):
    try:
        code = ask(skill, "get-skill-enablement-status", "--full-response").get("statusCode")
    except ErreurPC as exc:
        if getattr(exc, "status_code", None) != 404:
            raise
        code = 404
    if code not in (200, 204, 404):
        raise Refus("L’état des tests de développement n’est pas confirmé.")
    return code != 404


def _reconnu(profil, distant, base):
    if distant == base:
        return True
    if not distant or distant is _PAS_DE_MODELE:
        return False
    empreinte = assistant._empreinte(distant)
    for nom in ("modele_alexa", "tentative_alexa"):
        preuve = profil.get(nom) or {}
        if (preuve.get("skill") == profil.get("skill")
                and empreinte in (preuve.get("empreinte"), preuve.get("precedente"))):
            return True
    return False


def _installer(skill, profil, distant, base, cree, reparer):
    if distant is _PAS_DE_MODELE:
        if not cree or not assistant._service_initial(skill):
            raise Refus("Modèle absent sur un brouillon non vérifié. Contrôlez la console Amazon.")
        # Le tout premier PUT ne dispose pas d’ETag. Une deuxième lecture
        # doit toujours répondre explicitement 404 sur le brouillon créé ici.
        if _lire_modele(skill)[0] is not _PAS_DE_MODELE:
            raise Refus("Le modèle vient de changer. Relancez le diagnostic.")
        ask(skill, "set-interaction-model", "--locale", "fr-FR", "--interaction-model",
            "file:" + str(assistant.MODELE), "--full-response")
        return assistant._confirmer_compilation(skill, base,
                                               ("continue la lecture dans la cuisine", "ReprendreCuisine"))
    zones = zones_actives(profil) if profil else []
    if zones:
        return assistant.synchroniser(profil, zones)
    if _reconnu(profil, distant, base) and distant != base:
        raise Refus("Le modèle utilise des pièces non associées. Vérifiez la sélection dans Commandes Alexa.")
    return assistant.configurer(skill, reparer=reparer)


def executer(requete):
    """Pour les écritures, l’appelant refuse un relais actif et détient session.lock."""
    resultat = dict(ok=False, message="", skill="", autorise=False, geree=False,
                    active=False, differee=False, console=False, controles=[])
    etape = "Profil Amazon"

    def noter(message, ok=True):
        resultat["controles"].append(dict(nom=etape, ok=bool(ok), message=message))

    def finir(message, succes=False):
        resultat.update(ok=succes, message=message)
        return resultat

    try:
        action = requete.get("action")
        demande = requete.get("skill", "")
        if (action not in _ACTIONS or not isinstance(demande, str)
                or (demande and not assistant.SKILL.fullmatch(demande))):
            raise Refus("Sélectionnez une action et un identifiant de skill valides.")
        if not assistant.profil_present():
            raise Refus("Utilisez Connexion Amazon avec le compte développeur du foyer.")
        noter("Profil ASK de Studio Maison présent.")
        etape = "Compte développeur"
        vendeur = _vendeur()
        resultat["autorise"] = True
        noter("Accès à une organisation Amazon confirmé.")
        etape = "Brouillon Studio Maison"
        profil = charger_profil() if (dossier_pc() / "lecteur.dpapi").is_file() else {}
        if profil and demande and profil.get("skill") != demande:
            raise Refus("Cette skill ne correspond pas au foyer associé. Vérifiez les réglages.")
        demande = demande or profil.get("skill")
        diagnostic = action == "diagnostic_alexa"
        if not diagnostic and profil.get("temporaire"):
            raise Refus("Arrêtez le relais et restaurez d’abord la destination Alexa.")
        choix = assistant.retrouver()
        if choix is None or len(choix) > 1:
            resultat["console"] = True
            raise Refus(_HOMONYME)
        if choix:
            skill, = choix
            if demande and demande != skill:
                raise Refus("L’identifiant ne correspond pas au brouillon du compte connecté.")
            statut = "Brouillon français existant, aucun doublon créé."
        elif action == "installer_alexa" and not demande:
            resultat["console"] = True
            skill = _creer(vendeur)
            statut = "Création du brouillon français acceptée."
        else:
            raise Refus("Aucun brouillon correspondant. Vérifiez le compte ou utilisez Installer.")
        resultat["skill"] = skill
        noter(statut)
        etape = "Destination de développement"
        doc = _attendre_manifeste(skill)
        custom = doc["apis"]["custom"]
        if (set(doc["apis"]) != {"custom"} or custom.get("regions")
                or set(doc["publishingInformation"]["locales"]) != {"fr-FR"}):
            raise Refus("Vérifiez le type de skill, sa langue et sa destination.")
        cree = creation_locale(skill, vendeur)
        if not diagnostic and action == "installer_alexa" and not cree:
            marque = _tentative(vendeur)
            if marque:
                if (doc["publishingInformation"].get("testingInstructions") != _instructions(marque)
                        or "endpoint" in custom):
                    raise Refus(_INCONNUE)
                enregistrer_creation(skill, vendeur)
                _terminee()
                cree = True
        tunnel = profil.get("temporaire")
        if not ((diagnostic and tunnel and custom.get("endpoint") == tunnel)
                or (("endpoint" in custom or cree) and assistant.service_compatible(skill, doc))):
            raise Refus("Destination externe ou brouillon non reconnu. Aucune modification.")
        noter("Destination du kit vérifiée." if "endpoint" in custom else
              "Brouillon créé sur ce PC. Le relais fournira l’adresse.")
        resultat["console"] = False
        etape = "Modèle français"
        distant, _ = _lire_modele(skill)
        base = assistant._normaliser(json.loads(assistant.MODELE.read_bytes())["interactionModel"])
        connu = _reconnu(profil, distant, base)
        vide = cree if distant is _PAS_DE_MODELE else assistant._vierge(distant)
        if not connu and not vide:
            raise Refus("Modèle personnalisé ou inconnu. Aucune modification de la skill.")
        geree = cree or bool(profil.get("skill") == skill and connu)
        resultat["geree"] = geree
        if diagnostic or action == "retirer_alexa":
            compile = connu and assistant._statut_compilation(skill) == "SUCCEEDED"
            noter("Modèle reconnu et compilé." if compile else "Compilation à vérifier ou à reprendre.", compile)
            etape = "Tests de développement"
            active = _active(skill)
            resultat["active"] = active
            if diagnostic:
                noter("Tests activés." if active else "Tests à activer.", active)
                return finir("Skill de développement prête." if compile and active else
                             "Vérifiez les points signalés avant le démarrage.", compile and active)
            if not geree or not connu:
                raise Refus("La désactivation est réservée à une skill du foyer reconnue.")
            if active:
                if not assistant._service_initial(skill) or _lire_modele(skill)[0] != distant:
                    raise Refus("Amazon a changé depuis la vérification. Désactivation annulée.")
                recu = ask(skill, "delete-skill-enablement", "--full-response")
                if recu.get("statusCode") not in (200, 204) or _active(skill):
                    raise Refus("La désactivation des tests n’est pas confirmée. Relancez le diagnostic.")
            resultat["active"] = False
            noter("Tests de développement désactivés.")
            return finir("Intégration Alexa désactivée. Le brouillon Amazon est conservé.", True)
        reponse = _installer(skill, profil, distant, base, cree, action == "reparer_alexa")
        if not reponse.get("ok"):
            raise Refus(reponse["message"])
        noter("Modèle français compilé et relu.")
        etape = "Tests de développement"
        resultat.update(differee=bool(reponse.get("differee")), active=not reponse.get("differee"))
        noter("Activation prévue au démarrage du relais." if resultat["differee"] else
              "Activation confirmée par Amazon.", resultat["active"])
        return finir(reponse["message"], True)
    except Refus as erreur:
        message = str(erreur)
    except _ERREURS as erreur:
        code = getattr(erreur, "status_code", None)
        if code in (401, 403):
            resultat["autorise"] = False
            message = "Autorisation Amazon refusée. Vérifiez le compte développeur et reconnectez ASK."
        elif code == 429:
            message = "Amazon limite les requêtes. Patientez avant de relancer le diagnostic."
        elif etape == "Brouillon Studio Maison" and resultat["console"]:
            message = "Création non confirmée. Vérifiez la console Amazon avant de poursuivre."
        else:
            message = "Vérification incomplète. Contrôlez la connexion et relancez le diagnostic Alexa."
    noter(message, False)
    return finir(message)
