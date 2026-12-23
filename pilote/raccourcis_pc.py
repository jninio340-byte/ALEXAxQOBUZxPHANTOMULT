"""Phrases fixes de la skill Windows, sans identifiant de sortie fourni par Alexa."""
import hashlib
import json
import re
import unicodedata

from controle_pc import _verifier_recherche
from lambda_function import MEDIA, Refus
from modele_pieces import MAX_PIECES_ALEXA, generer, zones_actives
from pieces_pc import resume_pieces


_ACTIONS = {
    "Pause": ("Pause", ""), "Reprendre": ("Reprendre", ""),
    "Suivant": ("Titre suivant", ""), "Precedent": ("Titre précédent", ""),
    "Arreter": ("Arrêter la musique", ""), "Muet": ("Couper le son", ""),
    "Info": ("Titre en cours", ""), "Titre": ("Titre", "recherche"),
    "Artiste": ("Artiste", "recherche"), "Album": ("Album", "recherche"),
    "Playlist": ("Playlist", "recherche"), "Volume": ("Volume", "niveau"),
    "Minuterie": ("Minuterie", "minutes"),
}
_RESERVES = {"stop", "arrete", "annule", "annuler", "quitte", "quitter", "aide", "aide moi",
             "accueil", "retour", "merci", "termine", "terminer", "ferme", "fermer", "au revoir",
             "oui", "non", "partout", "toutes les pieces", "toute la maison"}
_LIMITE = 50
_ABSENT = "Ce raccourci n’est plus actif. Vérifiez la sélection dans Commandes Alexa."
_LIEU = re.compile(r" (?:au|aux|du|des|dans|sur|de|partout)(?: |$)")


def actions_raccourcis():
    return [dict(action=a, libelle=nom, champ=champ) for a, (nom, champ) in _ACTIONS.items()]


def _cle(phrase):
    texte = phrase.casefold().replace("œ", "oe").replace("æ", "ae").replace("-", " ").replace("'", " ")
    return " ".join("".join(c for c in unicodedata.normalize("NFD", texte)
                            if not unicodedata.combining(c)).split())


def _phrase(texte):
    if not isinstance(texte, str) or not texte.isprintable():
        raise Refus("Indiquez une phrase pour le raccourci.")
    phrase = " ".join(unicodedata.normalize("NFC", texte).replace("’", "'").lower().split())
    if (not 1 <= len(phrase) <= 60 or
            not re.fullmatch(r"[a-zà-öø-ÿœ]+(?:[ '-][a-zà-öø-ÿœ]+)*", phrase)):
        raise Refus("Utilisez de 1 à 60 caractères, avec des lettres, espaces, apostrophes ou tirets. "
                    "Écrivez les nombres en lettres.")
    cle = _cle(phrase)
    if cle in _RESERVES or re.search(r"\b(?:alexa|echo|amazon|ziggy|ordinateur|studio maison)\b", cle):
        raise Refus("Choisissez une phrase distincte des mots d’activation et des commandes Alexa.")
    return phrase


def _valider(profil, ligne, plafonds):
    if not isinstance(ligne, dict):
        raise Refus("Vérifiez les raccourcis du foyer.")
    phrase = _phrase(ligne.get("phrase"))
    zone, action = ligne.get("zone"), ligne.get("action")
    if not isinstance(zone, str) or zone not in plafonds:
        raise Refus("Choisissez une pièce enregistrée pour chaque raccourci.")
    if not isinstance(action, str) or action not in _ACTIONS:
        raise Refus("Choisissez une action de raccourci disponible.")
    valeur = ligne.get("valeur", "")
    if not isinstance(valeur, str):
        raise Refus("Vérifiez le paramètre du raccourci.")
    if action in MEDIA:
        _verifier_recherche(profil.get("qobuz"), MEDIA[action], valeur)
        valeur = valeur.strip()
    elif action in ("Volume", "Minuterie"):
        minimum, maximum = (0, plafonds[zone]) if action == "Volume" else (1, 180)
        if not re.fullmatch(r"[0-9]{1,3}", valeur) or not minimum <= int(valeur) <= maximum:
            if action == "Volume":
                raise Refus(f"Choisissez un volume de 0 à {maximum} % pour cette pièce.")
            raise Refus("Choisissez une durée de 1 à 180 minutes.")
        valeur = str(int(valeur))
    elif valeur:
        raise Refus("Cette action ne prend pas de paramètre.")
    return dict(phrase=phrase, action=action, zone=zone, valeur=valeur)


def _verifier_phrases(langue, raccourcis):
    """Interdire aussi les variantes accentuées et les collisions avec les champs libres."""
    cles = {_cle(r["phrase"]) for r in raccourcis}
    if len(cles) != len(raccourcis):
        raise Refus("Deux raccourcis ont la même phrase. Distinguez-les avant de continuer.")
    pieces = [v["name"]["value"] for t in langue.get("types", []) if t["name"] == "STUDIO_PIECE"
              for v in t["values"]]
    for intention in langue["intents"]:
        for texte in intention.get("samples", []):
            modele = _cle(texte)
            if intention["name"] == "ChoisirPiece":
                # « {zone} » seul réserve uniquement les noms prononcés des pièces
                # retenues. Un champ libre ici interdirait tous les raccourcis.
                if not any(_cle(texte.replace("{zone}", nom)) in cles for nom in pieces):
                    continue
            elif "{" in modele:
                # Un champ de recherche peut contenir plusieurs mots. Ne pas
                # détourner « joue … » ou « mets … » au profit d’un raccourci.
                segments = re.split(r"\{[a-z]+\}", modele)
                motif = ".+".join(re.escape(s) for s in segments)
                if not any(c.startswith(segments[0]) and re.fullmatch(motif, c) for c in cles):
                    continue
            elif modele not in cles:
                # Une formule sans pièce peut être suivie d'un lieu que le
                # modèle actuel ne connaît pas encore, par exemple la cuisine.
                if not (intention["name"].endswith("Ici") and any(
                        c.startswith(modele) and _LIEU.match(c, len(modele)) for c in cles)):
                    continue
            raise Refus("Cette phrase correspond déjà à une commande de Studio Maison. "
                        "Choisissez une autre expression, par exemple « ambiance jazz ».")


def valider_raccourcis(profil, raccourcis):
    """Valider les réglages locaux avant sauvegarde, sans appeler MA ni Amazon."""
    if not isinstance(raccourcis, list) or len(raccourcis) > _LIMITE:
        raise Refus(f"Créez au maximum {_LIMITE} raccourcis dans ce foyer.")
    plafonds = {p["zone"]: p["plafond"] for p in resume_pieces(profil)}
    lignes = [_valider(profil, r, plafonds) for r in raccourcis]
    if lignes:
        # La liste locale peut dépasser les vingt pièces du modèle vocal.
        # Vérifier les tournures réservées de chaque pièce cible dès l’édition.
        zones = list(dict.fromkeys(r["zone"] for r in lignes))
        for i in range(0, len(zones), MAX_PIECES_ALEXA):
            selection = zones[i:i+MAX_PIECES_ALEXA]
            generer(selection, [r for r in lignes if r["zone"] in selection])
        if len({_cle(r["phrase"]) for r in lignes}) != len(lignes):
            raise Refus("Deux raccourcis ont la même phrase.")
    return lignes


def nom_intention(raccourci):
    """L’identité dépend aussi de l’action afin de refuser un ancien ordre après édition."""
    contenu = json.dumps([raccourci[k] for k in ("phrase", "zone", "action", "valeur")],
                         ensure_ascii=False, separators=(",", ":"))
    suffixe = hashlib.sha256(contenu.encode()).hexdigest()[:24]
    return "Raccourci" + suffixe.translate(str.maketrans("0123456789", "ghijklmnop"))


def ajouter_au_modele(langue, zones, raccourcis):
    if not isinstance(raccourcis, list) or len(raccourcis) > _LIMITE:
        raise Refus("Liste de raccourcis invalide.")
    if not raccourcis:
        return
    for ligne in raccourcis:
        if (not isinstance(ligne, dict) or ligne.get("zone") not in zones
                or not isinstance(ligne.get("action"), str) or ligne["action"] not in _ACTIONS
                or not isinstance(ligne.get("valeur"), str) or _phrase(ligne.get("phrase")) != ligne["phrase"]):
            raise Refus("Vérifiez les raccourcis des pièces sélectionnées.")
    _verifier_phrases(langue, raccourcis)
    # Seuls la phrase et un nom d’intention opaque sont publiés. Les recherches
    # et niveaux de volume proviennent exclusivement du profil après compilation.
    for ligne in raccourcis:
        langue["intents"].append(dict(name=nom_intention(ligne), samples=[ligne["phrase"]]))


def selectionner(profil, zones):
    """N'envoyer que les phrases des pièces retenues pour la skill."""
    plafonds = {p["zone"]: p["plafond"] for p in resume_pieces(profil)}
    return [_valider(profil, r, plafonds) for r in profil.get("raccourcis", []) if r["zone"] in zones]


def _actifs(profil):
    if (profil.get("modele_alexa") or {}).get("version") != "1.4":
        return []
    zones = zones_actives(profil)
    plafonds = {p["zone"]: p["plafond"] for p in resume_pieces(profil)}
    actifs = []
    for ligne in profil.get("raccourcis_alexa", []):
        if ligne not in profil.get("raccourcis", []):
            continue
        try:
            if _valider(profil, ligne, plafonds) == ligne and ligne["zone"] in zones:
                actifs.append(ligne)
        except Refus:
            continue  # Pièce retirée ou plafond abaissé depuis la synchronisation.
    return actifs


def decrire_raccourcis(profil):
    actifs = _actifs(profil)
    return [dict(phrase=r["phrase"], zone=r["zone"], action=r["action"], valeur=r["valeur"],
                 routine="dis à studio maison " + r["phrase"], actif=r in actifs)
            for r in profil.get("raccourcis", [])]


def decoder_raccourci(intention, profil):
    """Une demande signée désigne un raccourci, jamais son lecteur ou ses paramètres."""
    if (not isinstance(intention, dict) or not isinstance(intention.get("name"), str)
            or intention.get("slots", {}) != {}):
        raise Refus(_ABSENT)
    choix = [r for r in _actifs(profil) if nom_intention(r) == intention["name"]]
    if len(choix) != 1:
        raise Refus(_ABSENT)
    ligne = choix[0]
    return dict(action=ligne["action"], zone=ligne["zone"], valeur=ligne["valeur"], destination=None)
