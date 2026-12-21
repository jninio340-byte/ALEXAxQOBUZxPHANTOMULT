"""Préparer le kit Alexa fr-FR, relire les essais ou interroger le profileur sur demande."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import mkdtemp
from zipfile import ZipFile, ZIP_DEFLATED

from connexion_pc import node_pc, runtime_embarque, script_ask
from console_pc import PROFIL_ASK
from lambda_function import NAMES


PILOTE = Path(__file__).resolve().parent
MODELE = PILOTE / "fr-FR.json"
COLONNES = ("Phrase", "Intention attendue", "Champ attendu", "Valeur attendue",
            "Intention observée", "Champ observé", "Valeur observée")
RECHERCHES = {"Titre": "les nuages de verre", "Artiste": "lila orme",
              "Album": "ciel de cuivre", "Playlist": "matin calme"}


def corpus():
    """Un exemple par commande en tête, puis toutes les autres formulations."""
    modele = json.loads(MODELE.read_bytes())["interactionModel"]["languageModel"]
    premiers, autres = [], []
    for intention in modele["intents"]:
        nom = intention["name"]
        if nom.startswith("AMAZON."):
            continue
        operation, _ = NAMES[nom]
        champ = valeur = ""
        if operation in RECHERCHES:
            champ, valeur = "recherche", RECHERCHES[operation]
        elif operation == "Volume":
            champ, valeur = "niveau", "5"
        for i, exemple in enumerate(intention["samples"]):
            phrase = exemple.format(recherche=valeur, niveau="cinq")
            # Privilégier la forme impérative avec l’unité du volume.
            cible = 2 if operation == "Volume" else 1
            groupe = premiers if i == min(cible, len(intention["samples"]) - 1) else autres
            groupe.append((phrase, nom, champ, valeur))
    lignes = premiers + autres
    if ({ligne[1] for ligne in premiers} != set(NAMES)
            or len({ligne[0] for ligne in lignes}) != len(lignes)):
        raise ValueError("Commandes absentes ou phrases ambiguës dans le modèle.")
    return lignes


def nouveau_dossier():
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    racine = (base / "StudioMaison" / "Alexa").resolve()
    if (racine.is_relative_to(PILOTE.parent)
            or any((p / ".git").exists() for p in (racine, *racine.parents))):
        raise ValueError("Le dossier des essais doit rester hors des dépôts Git.")
    racine.mkdir(parents=True, exist_ok=True, mode=0o700)
    return Path(mkdtemp(prefix="fr-FR-", dir=racine))


def preparer():
    lignes = corpus()
    dossier = nouveau_dossier()
    (dossier / MODELE.name).write_bytes(MODELE.read_bytes())
    (dossier / "ALEXA.md").write_bytes((PILOTE.parent / "ALEXA.md").read_bytes())
    with ZipFile(dossier / "lambda.zip", "x", ZIP_DEFLATED) as archive:
        archive.write(PILOTE / "lambda_function.py", "lambda_function.py")
    with (dossier / "tests.csv").open("x", encoding="utf-8-sig", newline="") as fichier:
        ecriture = csv.writer(fichier, delimiter=";")
        ecriture.writerow(COLONNES)
        ecriture.writerows((*ligne, "", "", "") for ligne in lignes)
    return dossier


def lire_reponse(donnees):
    """Conserver uniquement le choix d’Alexa, jamais les autres propositions ni les jetons."""
    selection = json.loads(donnees)["selectedIntent"]
    if selection is None:
        return "aucune", "", ""
    intention = selection["name"]
    if not isinstance(intention, str) or not re.fullmatch(r"[a-zA-Z0-9_.]+", intention):
        raise ValueError("Intention invalide.")
    slots = selection.get("slots") or {}
    if not isinstance(slots, dict):
        raise ValueError("Champs invalides.")
    if not slots:
        return intention, "", ""
    if len(slots) != 1:
        return intention, "plusieurs champs", ""
    champ, contenu = next(iter(slots.items()))
    if not re.fullmatch(r"[a-zA-Z0-9_]+", champ) or contenu["name"] != champ:
        raise ValueError("Nom de champ invalide.")
    valeur = contenu["value"]
    if valeur is None:
        valeur = ""
    # Éviter qu’un tableur interprète une valeur distante comme une formule.
    if (not isinstance(valeur, str) or len(valeur) > 240
            or not valeur.isprintable() or valeur.lstrip().startswith(("=", "+", "-", "@"))):
        raise ValueError("Valeur de champ invalide.")
    return intention, champ, valeur


def trouver_ask():
    """Utiliser ASK installé sur le PC, sans ajouter d’outil au PATH global."""
    if runtime_embarque():
        script = script_ask()
        if not script.is_file():
            raise ValueError("ASK CLI absent de l’application. Aucun énoncé envoyé.")
        return str(script)
    commande = shutil.which("ask")
    if not commande and os.environ.get("LOCALAPPDATA"):
        outils = Path(os.environ["LOCALAPPDATA"]) / "StudioMaison" / "Alexa" / "outils"
        lanceur = outils / "node_modules" / ".bin" / "ask.cmd"
        if lanceur.is_file():
            commande = str(lanceur)
    if not commande or Path(commande).resolve().is_relative_to(PILOTE.parent):
        raise ValueError("ASK CLI introuvable hors du dépôt. Aucun énoncé envoyé.")
    return commande


def profiler(skill_id, toutes=False):
    """Une requête indépendante par phrase, exclusivement sur le modèle de développement."""
    if not re.fullmatch(r"amzn1\.ask\.skill\.[a-zA-Z0-9-]{1,230}", skill_id):
        raise ValueError("Identifiant de skill attendu au format amzn1.ask.skill.…")
    commande = [trouver_ask()]
    profil = []
    if runtime_embarque():
        node = node_pc()
        if not node:
            raise ValueError("Node.js absent de l’application. Aucun énoncé envoyé.")
        commande.insert(0, node)
        profil = ["--profile", PROFIL_ASK]
    lignes = corpus()
    limite = len(lignes) if toutes else len(NAMES)
    # Le lanceur npm de Windows peut être un fichier .cmd. N’accepter que le texte du modèle.
    if any(not re.fullmatch(r"[\w '’.-]+", ligne[0]) for ligne in lignes):
        raise ValueError("Caractères inattendus dans les phrases du modèle.")
    chemin = nouveau_dossier() / "tests.csv"
    print("Relevé local", chemin, flush=True)
    interruption = None
    with chemin.open("x", encoding="utf-8-sig", newline="") as fichier:
        ecriture = csv.writer(fichier, delimiter=";")
        ecriture.writerow(COLONNES)
        for i, ligne in enumerate(lignes):
            observation = ("", "", "")
            if i < limite and interruption is None:
                try:
                    resultat = subprocess.run(
                        [*commande, "smapi", "profile-nlu", *profil, "--skill-id", skill_id,
                         "--stage", "development", "--locale", "fr-FR", "--utterance", ligne[0]],
                        cwd=chemin.parent, timeout=40, check=True, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                    observation = lire_reponse(resultat.stdout)
                except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
                    interruption = i + 1
            ecriture.writerow((*ligne, *observation))
            fichier.flush()
    if interruption is not None:
        raise ValueError(f"Essais interrompus à la phrase {interruption}. Résultats précédents conservés. "
                         "Vérifiez le profil ASK, les droits, la compilation fr-FR et les limites Amazon.")
    return chemin


def bilan(chemin):
    """Comparer au modèle local, même si les lignes ont été triées dans le tableur."""
    restants = {ligne[0]: ligne[1:] for ligne in corpus()}
    conformes, ecarts, manquants = 0, [], 0
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.reader(fichier, delimiter=";", strict=True)
        if next(lecteur, None) != list(COLONNES):
            raise ValueError("En-tête inattendu. Conservez le CSV UTF-8 séparé par des points-virgules.")
        for numero, ligne in enumerate(lecteur, 2):
            if len(ligne) != len(COLONNES) or restants.pop(ligne[0], None) != tuple(ligne[1:4]):
                raise ValueError(f"Ligne {numero} modifiée, dupliquée ou issue d’un autre modèle.")
            intention, champ, valeur = (texte.strip() for texte in ligne[4:])
            if not (intention or champ or valeur):
                manquants += 1
            elif (intention, champ, valeur.casefold()) == (ligne[1], ligne[2], ligne[3].casefold()):
                conformes += 1
            else:
                ecarts.append(numero)
    if restants:
        raise ValueError("Il manque des lignes. Conservez les phrases non testées dans le CSV.")
    return conformes, ecarts, manquants


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--bilan", type=Path, metavar="tests.csv",
                       help="comparer les observations du profileur au modèle actuel")
    modes.add_argument("--profiler", metavar="SKILL_ID",
                       help="envoyer un exemple par commande au profileur Amazon avec ASK CLI")
    parser.add_argument("--toutes", action="store_true",
                        help="avec --profiler, envoyer toutes les formulations au lieu d’une par commande")
    args = parser.parse_args(argv)
    if args.toutes and args.profiler is None:
        parser.error("--toutes requiert --profiler.")
    try:
        if args.profiler is not None:
            chemin = profiler(args.profiler, args.toutes)
        elif args.bilan is not None:
            chemin = args.bilan
        else:
            dossier = preparer()
            print("Kit local créé. Aucun essai envoyé à Amazon.")
            print(dossier)
            return 0
        conformes, ecarts, manquants = bilan(chemin)
    except (ValueError, KeyError, OSError, csv.Error) as erreur:
        parser.error(str(erreur))
    print(f"Résultats · {conformes} conformes · {len(ecarts)} écarts · "
          f"{manquants} sans observation")
    if ecarts:
        print("Lignes à revoir", ", ".join(map(str, ecarts)))
    return int(bool(ecarts or (args.bilan and manquants)))


if __name__ == "__main__":
    raise SystemExit(main())
