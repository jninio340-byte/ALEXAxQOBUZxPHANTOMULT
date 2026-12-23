"""Pont local du bureau Windows. Une requête et une réponse JSON, sans serveur entrant."""
from contextlib import contextmanager
import errno
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

from connexion_pc import (ErreurPC, MusicAssistant, adresse_privee, charger_profil,
                          dossier_pc, enregistrer_profil)
from console_pc import manifeste
from controle_pc import commande_pc, resultats_qobuz, verifier_destination
from dialogue_pc import configurer_dialogue, contexte_dialogue, etat_dialogue
from foyer_prive import raccourcis_bureau, suivre_routine
from interruption_pc import annuler as priorite_utilisateur, ouvrir as interrompre
from lambda_function import MEDIA, NAMES, Refus
from modele_pieces import MAX_PIECES_ALEXA, exemple, zones_actives
from pieces_pc import (commande_pieces, configurer_pieces, destination, inventaire,
                       resume_pieces)
from raccourcis_pc import actions_raccourcis, valider_raccourcis
from sendspin_pc import _programme, verifier_sortie
from tunnel_pc import configurer_tunnel, etat_tunnel
from zones_ha import importer_zones


RACINE = Path(__file__).resolve().parents[1]
MAX_REQUETE = 1024 * 1024
SILENCIEUX = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SKILL = re.compile(r"amzn1\.ask\.skill\.[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}")
PHASES = {"connecté", "arrêté", "lecture locale", "restauration à vérifier", "préparation du lecteur",
          "attente du lecteur ou du serveur", "reconnexion en attente", "connexion à Alexa",
          "attente du routage Amazon", "vérification du routage Amazon", "lecteur autonome à associer"}


@contextmanager
def verrou(modifier=False):
    """Utiliser le même verrou Windows que le lanceur. La consultation ne crée pas de fichier."""
    chemin = dossier_pc() / "session.lock"
    if not modifier and not chemin.exists():
        yield True
        return
    import msvcrt
    with chemin.open("a+b" if modifier else "rb") as fichier:
        try:
            msvcrt.locking(fichier.fileno(), msvcrt.LK_NBLCK if modifier else msvcrt.LK_NBRLCK, 1)
        except OSError as erreur:
            if erreur.errno != errno.EACCES:
                raise
            yield False
        else:
            try:
                yield True
            finally:
                msvcrt.locking(fichier.fileno(), msvcrt.LK_UNLCK, 1)


def relais_actif():
    with verrou() as libre:
        return not libre


def _phase():
    fichier = dossier_pc() / "automatique.json"
    try:
        if time.time() - fichier.stat().st_mtime > 180:
            return "état ancien"
        phase = json.loads(fichier.read_bytes())["etat"]
        if phase in PHASES and phase != "arrêté":
            return phase
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return "démarrage en cours"


def _texte(valeur):
    return " ".join(valeur.split())[:300] if isinstance(valeur, str) else ""


def _secondes(valeur):
    return valeur if type(valeur) in (float, int) and 0 <= valeur <= 31_536_000 and math.isfinite(valeur) else 0


def _fiche(piste):
    artistes = piste.get("artists") or []
    album = piste.get("album")
    return dict(titre=_texte(piste.get("name")),
                artiste=", ".join(_texte(a.get("name")) for a in artistes if isinstance(a, dict))[:300],
                album=_texte(album.get("name") if isinstance(album, dict) else album),
                duree=_secondes(piste.get("duration")))


def _joueur(service, profil, zone):
    if "pieces" in profil:
        return destination(service, profil, zone)
    if zone != "Salon":
        raise Refus("Affectez d’abord un lecteur à cette pièce.")
    natif = profil.get("natif")
    client = None
    if natif:
        verifier_sortie(natif)
        client = natif["client"]
    lecteur = (natif or profil).get("lecteur")
    if not lecteur:
        raise Refus("Choisissez la sortie du PC ou configurez les enceintes dans Pièces.")
    joueur = service("players/get", player_id=lecteur)
    verifier_destination(joueur, lecteur, client)
    return joueur


def _lecture(reponse, service, profil, groupe=None):
    if groupe is not None:
        from groupes_pc import etat_groupe
        joueur = etat_groupe(service, profil, groupe)
        reponse["nomGroupe"] = _texte(joueur.get("display_name") or joueur.get("name")) or "File commune"
        reponse["plafond"] = joueur.get("plafond", reponse["plafond"])
    else:
        joueur = _joueur(service, profil, reponse["piece"])
    lecteur = joueur["player_id"]
    niveau = joueur.get("volume_level")
    lecture = joueur.get("playback_state")
    reponse.update(lecteur=True, volume=niveau if type(niveau) is int and 0 <= niveau <= 100 else -1,
                   muet=joueur.get("volume_muted") is True,
                   lecture=lecture if lecture in ("playing", "paused") else "idle")
    media = joueur.get("current_media") or {}
    reponse.update(titre=_texte(media.get("title")), artiste=_texte(media.get("artist")),
                   album=_texte(media.get("album")), duree=_secondes(media.get("duration")),
                   position=_secondes(joueur.get("elapsed_time")))
    try:
        file = service("player_queues/get", queue_id=lecteur)
    except ErreurPC:
        return
    if not isinstance(file, dict) or file.get("queue_id") != lecteur:
        return
    reponse.update(aleatoire=file.get("shuffle_enabled") is True,
                   repetition=file.get("repeat_mode") if file.get("repeat_mode") in ("one", "all") else "off")
    item = file.get("current_item") or {}
    piste = item.get("media_item") or {}
    if not reponse["titre"]:
        reponse.update(_fiche(piste))
    duree = reponse["duree"] or _secondes(item.get("duration")) or _secondes(piste.get("duration"))
    position = _secondes(file.get("elapsed_time", reponse["position"]))
    reponse.update(duree=duree, position=min(position, duree) if duree else position)


def _adresse_vm():
    if not (dossier_pc().parents[1] / "machine.id").is_file():
        return ""
    script = RACINE / "windows" / "Reprendre-Studio.ps1"
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        sortie = subprocess.check_output(
            [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
             "RemoteSigned", "-File", str(script), "-VerificationSeule"],
            timeout=10, stderr=subprocess.DEVNULL, creationflags=SILENCIEUX)
    except (OSError, subprocess.SubprocessError):
        return ""
    texte = sortie.decode("ascii", "replace").strip()
    return adresse_privee(texte.removeprefix("STUDIO_IP=")) if texte.startswith("STUDIO_IP=") else ""


def etat(adresse="", piece="Salon", *, groupe=None, detecter=False):
    actif = relais_actif()
    resultat = dict(ok=True, message="", profil=False, adresse="", skill="", natif=False, sortie="",
                    serveur=False, qobuz=False, lecteur=False, relais=actif,
                    etat=_phase() if actif else "arrêté", connecte=False, volume=-1, lecture="idle",
                    titre="", artiste="", album="", duree=0, position=0, acces=False,
                    pieces=[], piece="", plafond=5, fixe=False, hote="", restauration=False,
                    zones_alexa=[], synchronise=False, groupe=groupe is not None,
                    automatique=False, routage=False)
    try:
        if not (dossier_pc() / "lecteur.dpapi").is_file():
            resultat["message"] = "Associez ce foyer à Music Assistant."
            adresse = adresse or _adresse_vm()
            if adresse:
                if not isinstance(adresse, str):
                    raise ValueError
                resultat["adresse"] = adresse_privee(adresse)
                MusicAssistant(resultat["adresse"]).verifier_serveur()
                resultat["serveur"] = True
            return resultat
        profil = charger_profil()
        from commandes_pc import modele_actuel
        from memoire_pc import minuteries
        natif = profil.get("natif") or {}
        pieces = resume_pieces(profil)
        for p in pieces:
            p["exemple"] = exemple(p["zone"])
        resultat["max_alexa"] = MAX_PIECES_ALEXA
        choix = next((p for p in pieces if p["zone"] == piece), pieces[0] if pieces else None)
        resultat.update(etat_tunnel(profil))
        resultat.update(etat_dialogue(profil))
        from smart_home import etat_smart
        resultat.update(raccourcis=raccourcis_bureau(profil), actions_raccourcis=actions_raccourcis(),
                        smart_home=etat_smart(profil), alexa_desactivee=bool(profil.get("alexa_desactivee")))
        resultat.update(pieces=pieces, piece=choix["zone"] if choix else "",
                        zones_alexa=zones_actives(profil), synchronise="zones_alexa" in profil,
                        plafond=choix["plafond"] if choix else 5,
                        restauration=bool(profil.get("temporaire") and not actif),
                        automatique=bool(pieces and (natif or profil.get("pieces"))),
                        routage=bool(actif and resultat["etat"] == "connecté" and profil.get("temporaire")))
        resultat.update(profil=True, adresse=adresse_privee(profil["adresse"]),
                        skill=profil["skill"] if SKILL.fullmatch(profil["skill"]) else "",
                        transfert_en_cours=profil.get("transfert_en_cours") is True,
                        natif=bool(natif), sortie=_texte(natif.get("sortie")))
        resultat["modele_actuel"] = modele_actuel(profil) and not resultat["alexa_desactivee"]
        if resultat["modele_actuel"]:
            from modele_pieces import exemples_commandes
            resultat["exemples_commandes"] = exemples_commandes(resultat["zones_alexa"])
        resultat["minuterie"] = minuteries(profil).get(resultat["piece"], 0)
        service = MusicAssistant(resultat["adresse"], profil["jeton"], delai=12 if detecter or groupe else 4)
        service.verifier_serveur(profil["serveur"])
        resultat["serveur"] = True
        sources = service("providers", provider_type="music")
        resultat["acces"] = True
        resultat["qobuz"] = any(s.get("instance_id") == profil["qobuz"] and s.get("domain") == "qobuz"
                                and s.get("available") for s in sources)
        if detecter:
            # Ne jamais ajouter une sortie à une pièce sans l’accord du foyer.
            try:
                affectes = {p["cle"] for p in pieces}
                appareils = inventaire(service, profil)["enceintes"]
                resultat["a_associer"] = sum(1 for e in appareils if e["cle"] not in affectes
                                             and e["cle"] != "pc" and e["disponible"])
            except (ErreurPC, Refus):
                pass
        if not choix:
            raise Refus("Choisissez un lecteur dans Pièces pour commencer.")
        _lecture(resultat, service, profil, groupe)
        resultat["connecte"] = bool(resultat["routage"] and resultat["lecteur"] and resultat["qobuz"]
                                    and not resultat["alexa_desactivee"])
    except (ErreurPC, Refus) as exc:
        resultat["message"] = str(exc)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        resultat["message"] = "Vérifiez l’adresse du serveur et l’association du foyer."
    return resultat


def sorties():
    exe = _programme()
    donnees = subprocess.check_output([str(exe), "-l"], cwd=exe.parent, timeout=8,
                                      stderr=subprocess.DEVNULL, creationflags=SILENCIEUX)
    liste = donnees.decode("utf-8-sig", "replace").partition("Input devices (")[0]
    noms = re.findall(r"^\s*\d+[ \t]+(.+?)[ \t]+directsound[ \t]+\d+ ch\b", liste, re.M | re.I)
    return list(dict.fromkeys("portaudio:directsound:" + nom for nom in noms
                              if nom.isprintable() and "\ufffd" not in nom))


def commande(requete):
    nom = requete.get("intention")
    if not isinstance(nom, str) or nom not in NAMES or NAMES[nom][0] == "Transferer":
        raise Refus("Choisissez une commande disponible dans cette pièce.")
    operation, zone = NAMES[nom]
    action = requete["action"]
    if action in ("rechercher", "choisir") and operation not in MEDIA:
        raise Refus("Choisissez une recherche de titre, d’artiste, d’album ou de playlist.")
    selection = requete.get("cle") if action == "choisir" else None
    if action == "choisir" and (not isinstance(selection, str) or not re.fullmatch("[a-f0-9]{64}", selection)):
        raise Refus("Sélectionnez un résultat Qobuz.")
    intention = {"name": nom}
    if operation in MEDIA or operation == "Volume":
        valeur = requete.get("valeur")
        if operation == "Volume" and type(valeur) is int:
            valeur = str(valeur)
        champ = "niveau" if operation == "Volume" else "recherche"
        intention["slots"] = {champ: {"value": valeur}}
    profil = charger_profil()
    zones = requete.get("zones", [zone])
    groupe = requete.get("groupe", False)
    noms = {p["zone"] for p in resume_pieces(profil)}
    if (not isinstance(zones, list) or not zones or not all(isinstance(z, str) and z in noms for z in zones)
            or len(zones) != len(set(zones)) or type(groupe) is not bool or (groupe and len(zones) < 2)):
        raise Refus("Choisissez des pièces distinctes avec un lecteur associé.")
    service = (MusicAssistant(profil["adresse"], profil["jeton"], delai=35) if len(zones) > 1
               else MusicAssistant(profil["adresse"], profil["jeton"]))
    service.verifier_serveur(profil["serveur"])
    if action == "rechercher":
        fiches = [dict(_fiche(piste), cle=cle) for cle, piste in
                  resultats_qobuz(service, profil["qobuz"], MEDIA[operation], valeur)]
        return dict(ok=True, resultats=fiches, message="" if fiches else "Aucun résultat disponible sur Qobuz.")
    priorite_utilisateur(profil, zones, operation)
    if "pieces" in profil:
        if groupe:
            from groupes_pc import commande_groupe
            message = commande_groupe(service, profil, intention, zones, selection=selection)
        else:
            message = commande_pieces(service, profil, intention, zones, selection=selection)
        return dict(ok=True, message=message)
    natif = profil.get("natif")
    if not natif and not profil.get("lecteur"):
        raise Refus("Choisissez d’abord une sortie dans Installation ou Pièces.")
    if natif:
        verifier_sortie(natif)
    message = commande_pc(service, (natif or profil)["lecteur"], profil["qobuz"], intention,
                          client_natif=natif["client"] if natif else None, selection=selection)
    return dict(ok=True, message=message)


def _lanceur(*options):
    return [sys.executable, "-B", "-X", "utf8", str(RACINE / "pilote" / "alexa_pc.py"), *options]


def _service(profil, delai=15):
    service = MusicAssistant(profil["adresse"], profil["jeton"], delai=delai)
    service.verifier_serveur(profil["serveur"])
    return service


def bilan():
    """Contrôles silencieux. Ne modifier ni le volume, ni une file, ni la skill."""
    controles = []

    def noter(nom, ok, detail):
        controles.append(dict(nom=nom, ok=bool(ok), message=detail))

    try:
        profil = charger_profil()
        service = _service(profil, delai=35)
        sources = service("providers", provider_type="music")
    except (ErreurPC, OSError, TypeError, KeyError, ValueError):
        noter("Music Assistant", False, "Associez le serveur et vérifiez sa disponibilité.")
    else:
        noter("Music Assistant", True, "Identité du serveur et accès au foyer confirmés.")
        qobuz = any(p.get("domain") == "qobuz" and p.get("instance_id") == profil["qobuz"]
                    and p.get("available") is True for p in sources)
        if qobuz:
            try:
                trouve = next(resultats_qobuz(service, profil["qobuz"], "track", "Get Lucky Daft Punk"), None)
            except (ErreurPC, Refus):
                noter("Qobuz", False, "La recherche a échoué. Vérifiez le catalogue dans Music Assistant.")
            else:
                noter("Qobuz", True, "Catalogue accessible." if trouve else
                      "La recherche répond sans titre lisible pour cet exemple. Essayez un autre titre.")
        else:
            noter("Qobuz", False, "Reconnectez la source Qobuz associée dans Music Assistant.")
        pieces = resume_pieces(profil)
        if not pieces:
            noter("Pièces", False, "Associez au moins un lecteur dans Pièces.")
        for piece in pieces:
            plafond = piece["plafond"]
            try:
                joueur = _joueur(service, profil, piece["zone"])
                niveau = joueur.get("volume_level")
                if type(niveau) is not int or not 1 <= niveau <= plafond or joueur.get("volume_muted"):
                    raise Refus(f"Réglez le lecteur entre 1 et {plafond} % et désactivez le mode muet.")
                noter(piece["zone"], True, f"Lecteur disponible à {niveau} %. Plafond de {plafond} %.")
            except (ErreurPC, Refus) as exc:
                noter(piece["zone"], False, str(exc))
        # La supervision teste l’URL, l’identité et la réponse Alexa via le simulateur
        # à chaque connexion. Ne pas interrompre le dialogue de l’utilisateur avec un second test.
        lie = relais_actif() and bool(profil.get("temporaire")) and _phase() == "connecté"
        fixe = etat_tunnel(profil)["fixe"]
        noter("Tunnel et Alexa", lie, ("Adresse fixe. " if fixe else "Adresse temporaire. ") +
              ("Ouverture confirmée par le simulateur pour cette connexion." if lie else
               "Démarrez le relais et attendez la confirmation d’Amazon."))
        vocales = zones_actives(profil)
        if pieces and (not vocales or "modele_alexa" in profil or len(vocales) != len(pieces)):
            noter("Commandes Alexa", bool(vocales),
                  f"{len(vocales)} pièce(s) commandable(s) sur {len(pieces)}. Vérifiez la sélection dans Commandes Alexa.")
    pret = all(c["ok"] for c in controles)
    return dict(ok=True, pret=pret, controles=controles,
                message="Contrôles terminés. Confirmez le son dans chaque pièce." if pret else
                "Vérifiez les points signalés puis relancez le test.")


def _gestion_alexa(requete):
    from installation_alexa import executer as installation
    if requete["action"] == "diagnostic_alexa":
        return installation(requete)
    with verrou(modifier=True) as libre:
        if not libre:
            raise Refus("Arrêtez le relais avant de modifier la skill.")
        resultat = installation(requete)
        if resultat["ok"] and (dossier_pc() / "lecteur.dpapi").is_file():
            # La compilation peut avoir enregistré de nouvelles preuves. Relire le
            # profil sous le même verrou avant de toucher uniquement au statut local.
            profil = charger_profil()
            if resultat.get("skill") != profil["skill"]:
                raise Refus("Le foyer a changé. Vérifiez la skill dans Gestion Alexa.")
            if requete["action"] == "retirer_alexa" and resultat.get("active") is False:
                enregistrer_profil(dict(profil, alexa_desactivee=True))
            elif profil.get("alexa_desactivee") and (resultat.get("active") or resultat.get("differee")):
                profil.pop("alexa_desactivee")
                enregistrer_profil(profil)
        return resultat


def executer(requete):
    if not isinstance(requete, dict):
        raise Refus("Requête invalide.")
    action = requete.get("action")
    if action == "etat":
        groupe = requete.get("zones", []) if requete.get("groupe") is True else None
        return etat(requete.get("adresse", ""), requete.get("piece", "Salon"),
                    groupe=groupe, detecter=requete.get("detecter") is True)
    if action == "importer_zones":
        profil = charger_profil()
        if requete.get("par_jeton") and requete.get("adresse") != profil["adresse"]:
            raise Refus("Le serveur a changé. Vérifiez le foyer avant de reprendre l’import.")
        zones = importer_zones(profil, requete.get("saisie"), requete.get("port", 80),
                               par_jeton=requete.get("par_jeton", False))
        return dict(ok=True, zones=zones, message="" if zones else "Aucune pièce trouvée dans Home Assistant.")
    if action == "bilan":
        return bilan()
    if action in ("diagnostic_alexa", "installer_alexa", "reparer_alexa", "retirer_alexa"):
        return _gestion_alexa(requete)
    if action == "routine":
        return suivre_routine(charger_profil(), requete)
    if action in ("smart_connecter", "smart_apercu", "smart_synchroniser", "smart_retirer", "smart_oublier"):
        from smart_home import executer as smart_home
        return smart_home(requete)
    if action in ("conversation", "detecter_echo", "associer_echo", "oublier_echo", "annuler_echo"):
        if action == "detecter_echo" and not relais_actif():
            raise Refus("Démarrez le relais 1.4 avant de détecter un Echo.")
        return configurer_dialogue(charger_profil(), requete)
    if action == "reveil_local":
        profil = charger_profil()
        zone, duree = requete.get("zone"), requete.get("duree")
        reglage, _ = contexte_dialogue(profil, None)
        if (not isinstance(zone, str) or zone not in reglage["zones"] or reglage["mode"] == "aucun"
                or type(duree) is not int or not 3 <= duree <= 20 or not relais_actif()):
            raise Refus("Vérifiez la pièce, le mode de conversation et le relais.")
        if not interrompre(profil, secrets.token_hex(32), [zone], dict(reglage, duree=duree), local=True):
            raise Refus("Interruption indisponible ou déjà gérée par la conversation.")
        return dict(ok=True, message="Mot détecté. Vérification du lecteur de la pièce.")
    if action in ("preparer_voix", "tester_voix"):
        from testeur_vocal import preparer, tester
        profil = charger_profil()
        if action == "preparer_voix":
            return preparer(profil)
        return tester(profil, requete.get("version"), requete.get("index"))
    if action == "option":
        from commandes_pc import option
        profil = charger_profil()
        nom = requete.get("operation")
        valeur = requete.get("valeur", "")
        cle = requete.get("cle")
        if nom == "Ajouter" and (not isinstance(cle, str) or not re.fullmatch("[a-f0-9]{64}", cle)):
            raise Refus("Sélectionnez un titre parmi les résultats Qobuz.")
        if nom == "Transferer":
            valeur = requete.get("destination") or valeur
        service = None if nom == "AnnulerMinuterie" else _service(profil, delai=35)
        message = option(service, profil, requete.get("zone"), nom, valeur, cle)
        return dict(ok=True, message=message)
    if action == "enceintes":
        profil = charger_profil()
        return dict(ok=True, message="", **inventaire(_service(profil), profil))
    if action in ("pieces", "tunnel", "synchroniser", "raccourcis"):
        with verrou(modifier=True) as libre:
            if not libre:
                raise Refus("Arrêtez le relais avant de modifier cette configuration.")
            profil = charger_profil()
            if action == "synchroniser":
                from assistant_alexa import synchroniser
                if profil.get("alexa_desactivee"):
                    raise Refus("Réactivez la skill dans Gestion Alexa avant de synchroniser les pièces.")
                if profil.get("temporaire"):
                    raise Refus("Restaurez la destination Alexa avant la synchronisation.")
                return synchroniser(profil, requete.get("zones"))
            if action == "tunnel":
                resultat = configurer_tunnel(profil, requete.get("fixe"), requete.get("hote", ""),
                                             requete.get("jeton", ""))
                return dict(ok=True, message="Configuration enregistrée. Démarrez le relais.", **resultat)
            if profil.get("temporaire"):
                raise Refus("Restaurez la destination Alexa avant de modifier les pièces ou les raccourcis.")
            if action == "raccourcis":
                lignes = valider_raccourcis(profil, requete.get("raccourcis"))
                modifie = dict(profil, raccourcis=lignes)
                enregistrer_profil(modifie)
                return dict(ok=True, raccourcis=raccourcis_bureau(modifie),
                            message="Raccourcis enregistrés. Synchronisez la sélection dans Commandes Alexa.")
            modifie = configurer_pieces(_service(profil), profil, requete.get("pieces"))
            pieces = resume_pieces(modifie)
            # Ne jamais reporter une phrase vocale sur une autre sortie ni
            # lui conserver une consigne de volume supérieure au nouveau plafond.
            avant = {p["zone"]: p["cle"] for p in resume_pieces(profil)}
            apres = {p["zone"]: p for p in pieces}
            for champ in ("raccourcis", "raccourcis_alexa"):
                if champ in profil:
                    modifie[champ] = [r for r in profil[champ] if r["zone"] in apres
                                      and avant.get(r["zone"]) == apres[r["zone"]]["cle"]
                                      and (r["action"] != "Volume"
                                           or int(r["valeur"]) <= apres[r["zone"]]["plafond"])]
            retires = len(profil.get("raccourcis", [])) - len(modifie.get("raccourcis", []))
            enregistrer_profil(modifie)
            message = ("Pièces enregistrées. Vérifiez les noms à synchroniser dans Commandes Alexa."
                       if pieces else "Toutes les pièces ont été retirées. Les lecteurs restent dans Music Assistant.")
            if retires:
                message += f" Raccourcis devenus incompatibles retirés : {retires}. Resynchronisez Alexa."
            return dict(ok=True, pieces=pieces, message=message)
    if action == "sorties":
        choix = sorties()
        return dict(ok=True, sorties=choix, message="" if choix else "Aucune sortie DirectSound disponible.")
    if action in ("commande", "rechercher", "choisir"):
        return commande(requete)
    if action not in ("connecter", "modifier", "associer", "demarrer", "arreter"):
        raise Refus("Action inconnue.")
    if action != "arreter" and relais_actif():
        raise Refus("Le relais est actif. Arrêtez-le avant de modifier son installation.")
    if action in ("connecter", "modifier"):
        skill = requete.get("skill")
        if not isinstance(skill, str) or not SKILL.fullmatch(skill):
            raise Refus("Vérifiez l’identifiant complet de la skill Studio Maison.")
        if action == "modifier":
            with verrou(modifier=True) as libre:
                if not libre:
                    raise Refus("Arrêtez le relais avant de modifier la skill.")
                profil = charger_profil()
                if profil.get("temporaire"):
                    raise Refus("Restaurez d’abord la configuration Alexa en arrêtant le relais.")
                if profil["skill"] == skill:
                    return dict(ok=True, message="Cette skill est déjà associée.")
                contenu, _ = manifeste(skill)
                from assistant_alexa import service_compatible
                if not service_compatible(skill, contenu):
                    raise Refus("La skill possède déjà un service personnalisé. Aucun changement.")
                profil.pop("compte", None)
                profil.pop("origine", None)
                profil.pop("zones_alexa", None)
                profil.pop("modele_alexa", None)
                profil.pop("tentative_alexa", None)
                profil.pop("raccourcis", None)
                profil.pop("raccourcis_alexa", None)
                profil.pop("alexa_desactivee", None)
                enregistrer_profil(dict(profil, skill=skill))
                return dict(ok=True, message="Skill modifiée. Relancez le relais pour vérifier son compte.")
        if not isinstance(requete.get("adresse"), str):
            raise Refus("Indiquez l’adresse IPv4 privée de la VM.")
        adresse = adresse_privee(requete["adresse"])
        args, delai = ["--bureau", "--connecter", adresse, skill], 325
        message = "Music Assistant et Qobuz sont associés."
        refus = "Vérifiez la connexion, l’arrêt du relais et la présence d’une seule source Qobuz disponible."
    elif action == "associer":
        sortie = requete.get("sortie")
        if sortie not in sorties():
            raise Refus("Choisissez une sortie DirectSound disponible.")
        args, delai = ["--associer-lecteur", "--sortie", sortie], 75
        message = "Lecteur autonome associé."
        refus = "Association impossible. Vérifiez le lecteur, la sortie et la disponibilité du serveur."
    elif action == "arreter":
        args, delai = ["--arreter"], 65
        message = "Arrêt demandé. La restauration de la destination Alexa peut prendre un moment."
        refus = "Vérifiez la restauration de la destination Alexa."
    else:
        profil = charger_profil()
        if not resume_pieces(profil):
            raise Refus("Affectez au moins un lecteur à une pièce avant de démarrer.")
        args = ["--automatique"] if profil.get("natif") or profil.get("pieces") else []
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        enfant = subprocess.Popen(_lanceur(*args), cwd=RACINE, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        for _ in range(25):
            if enfant.poll() is not None:
                break
            if relais_actif():
                return dict(ok=True, message="Démarrage du relais en cours.")
            time.sleep(0.12)
        raise Refus("Le démarrage du relais n’est pas confirmé. Vérifiez son état avant de recommencer.")
    resultat = subprocess.run(_lanceur(*args), cwd=RACINE, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=delai, creationflags=SILENCIEUX)
    return dict(ok=resultat.returncode == 0, message=message if resultat.returncode == 0 else refus)


def repondre(ligne):
    try:
        if len(ligne) > MAX_REQUETE:
            raise Refus("Requête trop longue.")
        return executer(json.loads(ligne.decode("utf-8-sig")))
    except (Refus, ErreurPC) as erreur:
        return dict(ok=False, message=str(erreur))
    except subprocess.TimeoutExpired:
        return dict(ok=False, message="Délai dépassé. Vérifiez l’état avant de répéter la demande.")
    except Exception:
        return dict(ok=False, message="Demande impossible. Vérifiez les réglages de ce foyer.")


if __name__ == "__main__":
    ligne = sys.stdin.buffer.readline(MAX_REQUETE + 1)
    resultat = json.dumps(repondre(ligne), ensure_ascii=False, allow_nan=False)
    sys.stdout.buffer.write((resultat + "\n").encode("utf-8", "replace"))
