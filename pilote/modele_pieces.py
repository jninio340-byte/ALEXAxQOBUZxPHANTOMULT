"""Modèle Alexa fr-FR du foyer Windows, distinct du modèle Lambda à deux zones."""
import hashlib
import json
from pathlib import Path
import re

from lambda_function import NAMES, Refus
from pieces_pc import cle_nom, nom_piece, resume_pieces


MODELE = Path(__file__).with_name("fr-FR.json")
_ACTIONS = {action for action, _ in NAMES.values()} - {"Transferer"}
# ASK accepte 250 intentions au total. Cinq sont intégrées, chaque pièce en utilise douze.
MAX_PIECES_ALEXA = (250 - 5) // len(_ACTIONS)
_UNITES = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf",
           "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize")


def _nombre(correspondance):
    """Les exemples Alexa utilisent des mots, y compris pour « Chambre 2 »."""
    chiffres = correspondance[0]
    if len(chiffres) > 2 or chiffres.startswith("0"):
        return " ".join(_UNITES[int(c)] for c in chiffres)
    n = int(chiffres)
    if n < len(_UNITES):
        return _UNITES[n]
    if n < 20:
        return "dix " + _UNITES[n - 10]
    dizaines = ("", "", "vingt", "trente", "quarante", "cinquante", "soixante",
                "soixante", "quatre vingt", "quatre vingt")
    d, reste = divmod(n, 10)
    if d in (7, 9):
        reste += 10
    if not reste:
        return dizaines[d] + ("s" if n == 80 else "")
    lien = " et " if reste in (1, 11) and d < 8 else " "
    unite = _UNITES[reste] if reste < len(_UNITES) else "dix " + _UNITES[reste - 10]
    return dizaines[d] + lien + unite


def _oral(zone):
    texte = re.sub(r"[0-9]+", lambda m: " " + _nombre(m) + " ", zone.lower())
    return re.sub(r" *- *", "-", " ".join(texte.split()))


def _suffixe(zone):
    cle = cle_nom(zone)
    if cle in ("salon", "cuisine"):
        return cle.capitalize()
    # ASK interdit les chiffres et les espaces dans un nom d’intention. L’identité
    # ne dépend ni de la position de la pièce dans la liste ni du lecteur affecté.
    code = hashlib.sha256(cle.encode()).hexdigest()[:20]
    return "Piece" + code.translate(str.maketrans("0123456789", "ghijklmnop"))


def _zones(zones):
    if not isinstance(zones, list) or not zones:
        raise Refus("Sélectionnez au moins une pièce pour Alexa.")
    if len(zones) > MAX_PIECES_ALEXA:
        raise Refus(f"Le modèle Alexa accepte {MAX_PIECES_ALEXA} pièces au maximum. "
                    "Sélectionnez les pièces à commander à la voix.")
    resultat, prononciations = {}, set()
    for zone in zones:
        if nom_piece(zone) != zone:
            raise Refus("Vérifiez le nom des pièces avant la synchronisation.")
        suffixe = _suffixe(zone)
        prononciation = _oral(cle_nom(zone))
        if suffixe in resultat or prononciation in prononciations:
            raise Refus("Deux noms de pièces se ressemblent. Distinguez-les avant de synchroniser Alexa.")
        resultat[suffixe] = zone
        prononciations.add(prononciation)
    return resultat


def zones_actives(profil):
    """Une ancienne intention ne doit jamais être redirigée vers une nouvelle pièce."""
    zones = [p["zone"] for p in resume_pieces(profil)]
    if "zones_alexa" not in profil and "modele_alexa" not in profil:
        return [z for z in zones if cle_nom(z) in ("salon", "cuisine")]
    preuve = profil.get("modele_alexa")
    publiees = profil.get("zones_alexa")
    if (not isinstance(preuve, dict) or not isinstance(publiees, list)
            or not profil.get("skill") or preuve.get("skill") != profil["skill"]
            or not profil.get("serveur") or preuve.get("serveur") != profil["serveur"]):
        return []
    return [zone for zone in zones if zone in publiees]


def resoudre(intention, zones):
    """Le lecteur et le plafond viennent exclusivement du profil, jamais de la demande."""
    nom = intention.get("name") if isinstance(intention, dict) else None
    for suffixe, zone in _zones(zones).items():
        for action in _ACTIONS:
            if nom == action + suffixe:
                # Le moteur local utilise le suffixe historique pour identifier l’action.
                return {"name": action + "Salon", "slots": intention.get("slots", {})}, zone
    raise Refus("Cette commande n’est pas disponible. Vérifiez les pièces synchronisées dans Studio Maison.")


def _formulations(zone):
    """Toujours fournir « dans la pièce … » en plus des tournures usuelles."""
    nom = _oral(zone)
    yield "dans la pièce " + nom, "de la pièce " + nom
    debut = cle_nom(zone).split()[0]
    if debut in ("terrasse", "mezzanine"):
        yield "sur la " + nom, "de la " + nom
    elif debut == "balcon":
        yield "sur le " + nom, "du " + nom
    elif debut in ("chambre", "salle", "cuisine", "cave", "buanderie", "bibliotheque", "maison",
                   "piscine", "cour", "suite", "piece", "douche", "loggia", "veranda"):
        yield "dans la " + nom, "de la " + nom
    elif debut in ("bureau", "garage", "salon", "jardin", "couloir", "sejour", "grenier",
                   "dressing", "studio", "patio", "sous", "hall"):
        yield "au " + nom, "du " + nom
        yield "dans le " + nom, "du " + nom
    elif debut in ("entree", "atelier", "etage", "escalier"):
        yield "dans l'" + nom, "de l'" + nom
    elif debut in ("toilettes", "combles"):
        yield "dans les " + nom, "des " + nom
    elif nom.startswith(("le ", "la ", "les ", "l'")):
        yield "dans " + nom, {"le": "du " + nom[3:], "les": "des " + nom[4:]}.get(debut, "de " + nom)


def exemple(zone):
    """Illustrer la commande dans le bureau, sans ouvrir de modèle ni contacter Amazon."""
    zone = nom_piece(zone)
    if cle_nom(zone) in ("salon", "cuisine"):
        lieu = "au salon" if cle_nom(zone) == "salon" else "dans la cuisine"
    else:
        expressions = _formulations(zone)
        generique = next(expressions)
        lieu = next(expressions, generique)[0]
    return f"joue {lieu} le titre get lucky"


def generer(zones):
    """Les phrases portent la pièce en clair afin de garder SearchQuery seul dans son exemple."""
    pieces = _zones(zones)
    modele = json.loads(MODELE.read_bytes())
    langue = modele["interactionModel"]["languageModel"]
    base = langue["intents"]
    sorties = [i for i in base if i["name"].startswith("AMAZON.")]
    expressions = set()
    for suffixe, zone in pieces.items():
        source = "Cuisine" if suffixe == "Cuisine" else "Salon"
        for intention in base:
            action, lieu = NAMES.get(intention["name"], (None, None))
            if lieu != source or action not in _ACTIONS:
                continue
            phrases = intention["samples"]
            if suffixe not in ("Salon", "Cuisine"):
                phrases = list(dict.fromkeys(
                    re.sub(r"au salon|du salon", lambda m: position if m[0] == "au salon" else origine, phrase)
                    for position, origine in _formulations(zone) for phrase in phrases))
            if expressions.intersection(phrases):
                raise Refus("Deux pièces génèrent la même phrase. Choisissez des noms plus distincts.")
            expressions.update(phrases)
            sorties.append(dict(intention, name=action + suffixe, samples=phrases))
    langue["intents"] = sorties
    if len(sorties) > 250 or len(json.dumps(modele, ensure_ascii=False).encode()) > 1_500_000:
        raise Refus("Le modèle dépasse la limite Amazon. Sélectionnez moins de pièces pour Alexa.")
    return modele
