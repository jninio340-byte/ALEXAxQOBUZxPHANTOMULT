"""Scripts Home Assistant du foyer, sans commande audio dans leur configuration.

Le transport est fourni par le pont local. Les opérations d'écriture supposent son
verrou exclusif et son stockage DPAPI. L'interface ne reçoit ni les codes d'événement
ni les valeurs de recherche. Un changement du foyer invalide les anciens codes.
"""
from collections import Counter, defaultdict
import re
import secrets
import unicodedata

from connexion_pc import ErreurPC
from lambda_function import Refus
from memoire_pc import _empreinte
from pieces_pc import _cible, resume_pieces
from raccourcis_pc import selectionner


_BASE = {
    "Pause": "Pause musique", "Reprendre": "Reprise musique", "Suivant": "Musique suivante",
    "Precedent": "Musique précédente", "Arreter": "Arrêt musique", "Muet": "Couper le son",
    "Son": "Rétablir le son",
}
_CHEMIN = "/api/config/script/config/studio_maison_"
_ENTITE = "script.studio_maison_"
_INVALIDE = "Vérifiez la liaison Home Assistant de ce foyer."
_PERIME = "Les scripts ont changé. Actualisez l’aperçu avant de continuer."


def _nom(texte):
    """Comparer aussi les noms accentués, les variantes de casse et les séparateurs."""
    texte = unicodedata.normalize("NFD", texte.casefold().replace("œ", "oe").replace("æ", "ae"))
    return "".join(c for c in texte if c.isalnum())


def _portee(profil, config):
    if not isinstance(config, dict):
        raise Refus(_INVALIDE)
    evenement = config.get("evenement")
    if (not isinstance(evenement, str) or not re.fullmatch(r"studio_maison_[a-f0-9]{32}", evenement)
            or not isinstance(config.get("scripts"), dict)
            or not all(isinstance(k, str) and re.fullmatch(r"[a-f0-9]{32}", k) for k in config["scripts"])):
        raise Refus(_INVALIDE)
    foyer = _empreinte(evenement, profil["serveur"], profil["skill"], profil["qobuz"])
    for ligne in config["scripts"].values():
        if not isinstance(ligne, dict) or ligne.get("foyer") != foyer:
            raise Refus(_INVALIDE)
        if not (ligne.get("courant") or ligne.get("attente")):
            raise Refus(_INVALIDE)
    return foyer


def _propositions(profil, config):
    portee = _portee(profil, config)
    sorties = {}
    for p in resume_pieces(profil):
        zone = p["zone"]
        _, lecteur = _cible(profil, zone, profil.get("pieces"))
        sorties[zone] = _empreinte(portee, p["cle"], lecteur, profil.get("natif") if p["cle"] == "pc" else None)

    propositions = {}

    def ajouter(nom, zone, action, valeur=""):
        # Le libellé et la pièce peuvent être renommés sans perdre l'entité
        # Alexa. Un autre lecteur ou paramètre impose une nouvelle clé.
        cle = _empreinte(sorties[zone], action, valeur)[:32]
        propositions.setdefault(cle, dict(nom=nom, zone=zone, action=action, valeur=valeur))

    # Une scène ne peut pas renvoyer le titre du morceau en réponse vocale.
    # Pour une même commande, le premier raccourci prime sur le nom par défaut.
    for r in selectionner(profil, sorties):
        if r["action"] != "Info":
            ajouter(r["phrase"], r["zone"], r["action"], r["valeur"])
    for zone in sorties:
        for action, nom in _BASE.items():
            ajouter(f"{nom} {zone}", zone, action)
    return propositions


def _script(config, fiche):
    return dict(alias=fiche["nom"], description="Commande du foyer gérée par Studio Maison.",
                mode="single", sequence=[dict(event=config["evenement"], event_data=dict(code=fiche["code"]))])


def _valide(fiche, attendu):
    return (isinstance(fiche, dict) and isinstance(fiche.get("code"), str)
            and bool(re.fullmatch(r"[a-f0-9]{64}", fiche["code"]))
            and fiche == dict(attendu, code=fiche["code"]))


def commandes(profil, config):
    """Ne pas traiter d’événement pour une commande retirée ou encore en attente."""
    souhaits = _propositions(profil, config)
    actifs = {}
    doublons = set()
    for cle, ligne in config["scripts"].items():
        if "attente" in ligne or cle not in souhaits:
            continue
        fiche = ligne.get("courant")
        if not _valide(fiche, souhaits[cle]):
            continue
        code = fiche["code"]
        if code in actifs:
            doublons.add(code)
        actifs[code] = {k: fiche[k] for k in ("zone", "action", "valeur")}
    return {k: v for k, v in actifs.items() if k not in doublons}


def verifier_commande(api, profil, config, code):
    """Relire le script émetteur. Seule la commande du registre local est utilisable."""
    if not isinstance(code, str) or not re.fullmatch(r"[a-f0-9]{64}", code):
        raise Refus(_INVALIDE)
    ordre = commandes(profil, config).get(code)
    if ordre:
        for cle, ligne in config["scripts"].items():
            courant = ligne.get("courant")
            if courant and courant.get("code") == code:
                if api("GET", _CHEMIN + cle) == _script(config, courant):
                    return ordre
                break
    raise Refus("Script absent ou modifié. Vérifiez la synchronisation Home Assistant.")


def _inventaire(api):
    etats = api("GET", "/api/states")
    if not isinstance(etats, list):
        raise ErreurPC("Impossible de vérifier les noms déjà utilisés dans Home Assistant.")
    entites = {}
    noms = defaultdict(set)
    for etat in etats:
        if (not isinstance(etat, dict) or not isinstance(etat.get("entity_id"), str)
                or not isinstance(etat.get("attributes", {}), dict)):
            raise ErreurPC("Inventaire Home Assistant incomplet.")
        identifiant = etat["entity_id"]
        if identifiant in entites:
            raise ErreurPC("Inventaire Home Assistant ambigu.")
        entites[identifiant] = etat
        libelle = (etat.get("attributes") or {}).get("friendly_name")
        if isinstance(libelle, str) and libelle:
            noms[_nom(libelle)].add(identifiant)
        noms[_nom(identifiant.partition(".")[2])].add(identifiant)
    return entites, noms


def _occupe(etat):
    if etat is None:
        return False
    return (not isinstance(etat, dict) or etat.get("state") != "off"
            or not isinstance(etat.get("attributes", {}), dict)
            or etat.get("attributes", {}).get("current", 0) != 0)


def _reconnaitre(config, ligne, distant):
    if distant is not None:
        for candidat in (ligne.get("attente"), ligne.get("courant")):
            if candidat and _script(config, candidat) == distant:
                return candidat
    return None


def _statut(config, ligne, attendu, distant, etat, doublon):
    if not ligne and (distant is not None or etat is not None):
        return "conflit", "Cet identifiant Home Assistant appartient à un autre script."
    if distant is not None and not _reconnaitre(config, ligne, distant):
        return "conflit", "Configuration modifiée hors de Studio Maison. Script préservé."
    if _occupe(etat):
        return "conflit", "Script en cours ou indisponible. Réessayez une fois au repos."
    if distant is None and etat is not None:
        return "conflit", "L’entité existe mais sa configuration est absente. Actualisez la liste."
    if not attendu:
        return "retirer", "Cette commande n’est plus configurée dans le foyer."
    if doublon:
        return "conflit", "Nom déjà utilisé dans le foyer. Choisissez un autre nom."
    if distant is None:
        return "creer", "Script manquant à rétablir." if ligne else "Nouveau script."
    if ("attente" not in ligne and _valide(ligne.get("courant"), attendu)
            and distant == _script(config, ligne["courant"])):
        return "ok", "Configuration vérifiée."
    return "modifier", "Mise à jour de la commande ou reprise d’une synchronisation interrompue."


def _apercu(api, profil, config):
    souhaits = _propositions(profil, config)
    entites, noms = _inventaire(api)
    quantite = Counter(_nom(r["nom"]) for r in souhaits.values())
    lignes, distants = [], {}
    for cle in dict.fromkeys([*souhaits, *config["scripts"]]):
        ligne = config["scripts"].get(cle, {})
        attendu = souhaits.get(cle)
        fiche = attendu or ligne.get("courant") or ligne.get("attente")
        entite = _ENTITE + cle
        nom = _nom(fiche["nom"])
        doublon = quantite[nom] > 1 or bool(noms[nom] - {entite})
        # Les nouvelles propositions sans entité sont vérifiées sur disque
        # avant toute écriture, pour éviter une requête par proposition inutilisée.
        distant = api("GET", _CHEMIN + cle) if ligne or entite in entites else None
        distants[cle] = distant
        etat, detail = _statut(config, ligne, attendu, distant, entites.get(entite), doublon)
        lignes.append(dict(cle=cle, nom=fiche["nom"], zone=fiche["zone"], action=fiche["action"],
                           etat=etat, detail=detail, gere=bool(ligne)))
    version = _empreinte(config["evenement"], lignes, souhaits, config["scripts"], distants)
    return dict(ok=True, message="Aperçu des scripts du foyer.", scripts=lignes, version=version), souhaits, distants


def _conserver(config, sauver, cle, ligne):
    # Conserver même les autres réglages du pont. Ne jamais activer le code
    # en mémoire avant confirmation de la sauvegarde locale.
    scripts = config["scripts"].copy()
    if ligne is None:
        scripts.pop(cle, None)
    else:
        scripts[cle] = ligne
    sauver(dict(config, scripts=scripts))
    config["scripts"] = scripts


def _reverifier(api, cle, distant):
    # HA ne propose pas de If-Match pour cet éditeur. Relire le contenu juste
    # avant de le remplacer, y compris si l'entité n'apparaît pas encore.
    etat = api("GET", "/api/states/" + _ENTITE + cle)
    if (_occupe(etat) or (etat is not None and distant is None)
            or (etat is not None and etat.get("entity_id") != _ENTITE + cle)
            or api("GET", _CHEMIN + cle) != distant):
        raise Refus(_PERIME)


def _appliquer(api, config, sauver, cle, attendu, distant, foyer):
    chemin = _CHEMIN + cle
    precedent = _reconnaitre(config, config["scripts"].get(cle, {}), distant)
    if attendu and _valide(precedent, attendu):
        suivant = precedent
    else:
        suivant = dict(attendu, code=secrets.token_hex(32)) if attendu else None
    cible = _script(config, suivant) if suivant else None
    _reverifier(api, cle, distant)
    if cible != distant:
        # La réponse peut se perdre après l'écriture. Conserver les deux
        # définitions reconnues et désactiver le traitement pendant la mutation.
        _conserver(config, sauver, cle, dict(foyer=foyer, courant=precedent, attente=suivant))
        _reverifier(api, cle, distant)
        retour = api("POST", chemin, cible) if cible else api("DELETE", chemin)
        if not isinstance(retour, dict) or retour.get("result") != "ok" or api("GET", chemin) != cible:
            raise ErreurPC("Home Assistant n’a pas confirmé le changement. Actualisez l’aperçu.")
    _conserver(config, sauver, cle, dict(foyer=foyer, courant=suivant) if suivant else None)


def synchroniser(api, profil, config, operation, sauver, selection=None, version=None):
    """Afficher les propositions ou appliquer seulement les clés explicitement choisies."""
    if operation not in ("apercu", "synchroniser", "retirer"):
        raise Refus("Opération de scripts inconnue.")
    if operation != "apercu" and (not isinstance(selection, list) or not selection
            or not all(isinstance(c, str) for c in selection) or len(set(selection)) != len(selection)):
        raise Refus("Sélectionnez les scripts concernés dans l’aperçu.")
    apercu, souhaits, distants = _apercu(api, profil, config)
    if operation == "apercu":
        return apercu
    if version is not None and version != apercu["version"]:
        raise Refus(_PERIME)
    lignes = {r["cle"]: r for r in apercu["scripts"]}
    foyer = _portee(profil, config)
    retrait = operation == "retirer"
    for cle in selection:
        ligne = lignes.get(cle)
        if (not ligne or ligne["etat"] in ("erreur", "conflit")
                or (retrait and not ligne["gere"]) or (not retrait and cle not in souhaits)):
            raise Refus(_PERIME)
    for cle in selection:
        if retrait or lignes[cle]["etat"] != "ok":
            _appliquer(api, config, sauver, cle, None if retrait else souhaits[cle], distants[cle], foyer)
    bilan, _, _ = _apercu(api, profil, config)
    bilan["message"] = ("Sélection retirée. Vérifiez les scènes exposées à Alexa." if retrait else
                        "Scripts vérifiés. Choisissez les scènes à exposer à Alexa dans Home Assistant.")
    return bilan
