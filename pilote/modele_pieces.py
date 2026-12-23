"""Modèle Alexa fr-FR du foyer Windows, distinct du modèle Lambda à deux zones."""
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from lambda_function import NAMES, Refus
from lexique_pc import COMMANDES, RECHERCHES, recherches, variantes
from pieces_pc import cle_nom, nom_piece, resume_pieces


MODELE = Path(__file__).with_name("fr-FR.json")
_ACTIONS = {action for action, _ in NAMES.values()} - {"Transferer"}
# Les ordres partagés utilisent un champ de pièce. La recherche libre exige
# des exemples dédiés à chaque destination pour rester seule dans sa phrase.
MAX_PIECES_ALEXA = 20
_TYPES = {"recherche": "AMAZON.SearchQuery", "zone": "STUDIO_PIECE",
          "destination": "STUDIO_PIECE", "minutes": "AMAZON.NUMBER", "niveau": "AMAZON.NUMBER"}
_COLLECTIVES = ("Titre", "Artiste", "Album", "Playlist", "Musique", "Pause", "Arreter")
_TOUT = ("partout", "dans toutes les pièces", "dans toute la maison")
_INCONNUE = "Cette pièce n’est pas synchronisée avec Alexa. Précisez une pièce du foyer."
_INVALIDE = "La commande est ambiguë. Précisez l’action et une seule pièce."
QUESTION_MUSIQUE = "Que voulez-vous écouter ?"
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
        if (suffixe in resultat or prononciation in prononciations or
                prononciation in {"partout", "toutes les pieces", "toute la maison"}):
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


def _lieux(zone):
    paires = list(_formulations(zone))
    return paires[1:] + paires[:1]


def _partages(zones):
    """Conserver les prépositions des pièces, remplacer leur nom par un champ."""
    for zone in zones:
        for lieu, origine in _lieux(zone):
            nom = _oral(zone)
            # « le bureau » donne « du bureau ». Le nom complet reste le
            # champ attendu pour « de la pièce le bureau ».
            if lieu.endswith(nom):
                origine_type = origine.removesuffix(nom) + "{zone}" if origine.endswith(nom) else "de la pièce {zone}"
                yield lieu.removesuffix(nom) + "{zone}", origine_type


def _ajouter(sorties, expressions, nom, echantillons):
    # ASK exige un espace avant chaque champ, y compris après une élision.
    # Conserver les apostrophes des mots fixes (« l'atelier », « l'album »).
    phrases = list(dict.fromkeys(" ".join(s.replace("l'{", "l {").split()) for s in echantillons))
    if expressions.intersection(phrases):
        raise Refus("Deux pièces génèrent la même phrase. Choisissez des noms plus distincts.")
    expressions.update(phrases)
    champs = set(re.findall(r"\{([a-z]+)\}", " ".join(phrases)))
    intention = dict(name=nom, samples=phrases)
    if champs:
        intention["slots"] = [dict(name=c, type=t) for c, t in _TYPES.items() if c in champs]
    sorties.append(intention)


def dialogue_musical():
    """Une réponse libre peut se limiter au nom d'un titre ou d'un artiste."""
    cle = "Elicit.Slot.StudioMaison.Recherche"
    champ = dict(name="recherche", type="AMAZON.SearchQuery", confirmationRequired=False,
                 elicitationRequired=True, prompts=dict(elicitation=cle))
    intention = dict(name="MusiqueIci", confirmationRequired=False, prompts={}, slots=[champ])
    return dict(dialog=dict(delegationStrategy="SKILL_RESPONSE", intents=[intention]),
                prompts=[dict(id=cle, variations=[dict(type="PlainText", value=QUESTION_MUSIQUE)])])


def generer(zones, raccourcis=None):
    """Créer le modèle fr-FR de cette installation, sans modifier fr-FR.json."""
    pieces = _zones(zones)
    modele = json.loads(MODELE.read_bytes())
    langue = modele["interactionModel"]["languageModel"]
    sorties = [i for i in langue["intents"] if i["name"].startswith("AMAZON.")]
    expressions = set()
    langue["types"] = [dict(name="STUDIO_PIECE", values=[
        dict(id=suffixe, name={"value": _oral(zone)}) for suffixe, zone in sorted(pieces.items())
    ])]
    for suffixe, zone in pieces.items():
        lieux = _lieux(zone)
        _ajouter(sorties, expressions, "Pause" + suffixe,
                 (s for lieu, origine in lieux for s in variantes("Pause", lieu, origine)))
        for action in RECHERCHES:
            _ajouter(sorties, expressions, action + suffixe,
                     (s for lieu, _ in lieux for s in recherches(action, lieu)))

    paires = list(dict.fromkeys(_partages(zones)))
    lieux = list(dict.fromkeys(["{zone}", "au {zone}", "dans le {zone}", "dans la {zone}",
                               "sur {zone}", "sur le {zone}", "sur l {zone}", "pour {zone}",
                               "pour le {zone}", "dans la pièce {zone}"] + [lieu for lieu, _ in paires]))
    _ajouter(sorties, expressions, "ChoisirPiece",
             [*lieux, "pièce {zone}", "le {zone}", "la {zone}", "l {zone}", "{zone} s'il te plaît",
              "je choisis {zone}", "choisis {zone}", "je voudrais {zone}"] +
             [f"{verbe} {lieu}" for lieu in lieux if lieu != "{zone}"
              for verbe in ("joue", "mets la musique", "de la musique")])
    for action in COMMANDES:
        if action != "Pause":
            _ajouter(sorties, expressions, action + "Piece",
                     (s for lieu, origine in paires for s in variantes(action, lieu, origine)))
        _ajouter(sorties, expressions, action + "Ici", variantes(action, "", ""))
    for action in RECHERCHES:
        phrases = list(recherches(action, ""))
        if action in ("Titre", "Artiste", "Album", "Playlist"):
            phrases += [f"{amorce} {{recherche}}" for amorce in RECHERCHES[action]
                        if amorce not in ("du", "de")]
            phrases.append(action.lower() + " {recherche}")
        _ajouter(sorties, expressions, action + "Ici", phrases)
        if action == "Musique":
            # Le champ seul est autorisé comme réponse à une question, jamais
            # comme exemple global qui concurrencerait pause, volume ou arrêt.
            sorties[-1]["slots"][0]["samples"] = ["{recherche}", "joue {recherche}", "mets {recherche}"]
    modele["interactionModel"].update(dialogue_musical())
    for action in _COLLECTIVES:
        _ajouter(sorties, expressions, action + "Partout",
                 (s for lieu in _TOUT for s in (recherches(action, lieu) if action in RECHERCHES
                                                else variantes(action, lieu, "de toute la maison"))))
    # Même sans deuxième pièce, reconnaître un transfert pour le refuser
    # explicitement, plutôt que de le confondre avec une reprise de lecture.
    destinations = ["vers la pièce {destination}", "vers {destination}", "vers le {destination}",
                    "vers la {destination}", "vers l'{destination}", "vers les {destination}",
                    "au {destination}", "dans la {destination}", "dans le {destination}"]
    destinations.extend(lieu.replace("{zone}", "{destination}") for lieu, _ in paires)
    origines = list(dict.fromkeys(["du {zone}", "de la {zone}"] + [o for _, o in paires]))
    verbes = ["transfère la musique", "déplace la musique", "fais passer la musique", "transfère la lecture"]
    _ajouter(sorties, expressions, "TransfererPiece",
             (f"{v} {o} {d}" for v in verbes for o in origines for d in destinations))
    _ajouter(sorties, expressions, "TransfererIci",
             (f"{v} {d}" for v in verbes for d in destinations))
    langue["intents"] = sorties
    if raccourcis is not None:
        from raccourcis_pc import ajouter_au_modele
        ajouter_au_modele(langue, zones, raccourcis)
    if len(sorties) > 250 or len(json.dumps(modele, ensure_ascii=False).encode()) > 1_500_000:
        raise Refus("Le modèle dépasse la limite Amazon. Sélectionnez moins de pièces pour Alexa.")
    return modele


def _piece(valeur, zones):
    """Un champ libre n’est jamais un identifiant de lecteur, même après résolution Alexa."""
    prononce = _oral(cle_nom(re.sub(r"\s*['’]\s*", "'", valeur)))
    choix = [z for z in zones if _oral(cle_nom(z)) == prononce]
    if len(choix) != 1:
        raise Refus(_INCONNUE)
    return choix[0]


def _champs(intention, attendus, dedie=False):
    champs = intention.get("slots", {})
    if not isinstance(champs, dict):
        raise Refus(_INVALIDE)
    resultat = {}
    for nom, champ in champs.items():
        # Un ancien nom d’intention situe déjà sa destination de manière
        # univoque. Une éventuelle zone supplémentaire n’est jamais suivie.
        if dedie and nom == "zone":
            continue
        if nom not in attendus or not isinstance(champ, dict) or champ.get("name", nom) != nom:
            raise Refus(_INVALIDE)
        valeur = champ.get("value")
        if (not isinstance(valeur, str) or not valeur.isprintable()
                or not 1 <= len(valeur.strip()) <= 240):
            raise Refus(_INVALIDE)
        resultat[nom] = " ".join(valeur.split())
    if resultat.keys() != attendus:
        raise Refus(_INVALIDE)
    return resultat


def _sans_file(texte):
    return re.sub(r" (?:à|dans) la (?:file(?: d' *attente)?|queue)$", "", texte, flags=re.I)


def _sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if not unicodedata.combining(c))


def _separer_recherche(texte, zone, zones, precis):
    """Identifier « get lucky au salon » dans le champ libre de fin de phrase.

    On retire uniquement un lieu complet reconnu, au début ou à la fin.
    Une demande qui nomme deux sorties ou une pièce inconnue est bloquée.
    """
    lieux = {}
    for nom in zones:
        for lieu, _ in _lieux(nom):
            lieux[_sans_accents(lieu)] = nom
            # Un slot libre peut contenir « chambre 2 » ou « chambre deux ».
            if _oral(nom) != nom.lower() and lieu.endswith(_oral(nom)):
                lieux[_sans_accents(lieu.removesuffix(_oral(nom)) + nom)] = nom
    lieux.update(dict.fromkeys(map(_sans_accents, _TOUT), "*"))
    # Dans « joue au salon le titre Au soleil », le lieu est déjà explicite.
    # Le début de la requête appartient alors au titre, y compris « au ».
    debut_titre = precis and zone is not None
    normalise = _sans_accents(texte)
    for lieu in sorted(lieux, key=len, reverse=True):
        debut = not debut_titre and normalise.startswith(lieu + " ")
        fin = normalise.endswith(" " + lieu)
        if not debut and not fin:
            continue
        if (debut and fin) or (zone is not None and zone != lieux[lieu]):
            raise Refus(_INVALIDE)
        zone = lieux[lieu]
        texte = texte[len(lieu) + 1:] if debut else texte[:-len(lieu) - 1]
        break
    # Une amorce de lieu restante ne doit jamais provoquer une lecture
    # dans la pièce mémorisée à la place de celle demandée.
    amorce = re.compile(r"(?:^| )(?:(?:au|aux|(?:dans|sur) (?:le|la|les)|partout)(?= |$)|"
                        r"(?:dans|sur) l')", re.I)
    if amorce.search(texte, 1 if debut_titre else 0):
        raise Refus(_INCONNUE)
    return texte, zone


def _media(action, texte, zone, zones):
    texte = unicodedata.normalize("NFC", texte).replace("’", "'")
    # Alexa peut séparer l’apostrophe dans « d' attente » ou « l' entrée ».
    texte = re.sub(r"\s*'\s*", "'", texte)
    if action == "Musique":
        # « Joue au bureau » peut aussi arriver en recherche avec « au bureau »
        # comme unique valeur. Ce n'est jamais un titre à transmettre à Qobuz.
        for piece in zones:
            lieux = [_oral(piece), *(lieu for lieu, _ in _lieux(piece))]
            if _sans_accents(texte) in map(_sans_accents, lieux):
                if zone and zone != piece:
                    raise Refus(_INVALIDE)
                return "Choisir", "", piece
    if action == "Ajouter":
        texte = _sans_file(texte)
    texte, zone = _separer_recherche(texte, zone, zones, action != "Musique")
    if action == "Ajouter":
        texte = _sans_file(texte)
    if action == "Musique":
        # L’AMAZON.SearchQuery de « joue … » peut englober le type de
        # recherche. Respecter ce choix avant la recherche titre/artiste.
        for categorie in ("Titre", "Artiste", "Album", "Playlist"):
            debuts = (*RECHERCHES[categorie], categorie.lower())
            if texte.lower() in debuts:
                return "Choisir", categorie, zone
            amorce = next((p for p in debuts if texte.lower().startswith(p + " ")), None)
            if amorce:
                action, texte = categorie, texte[len(amorce) + 1:]
                break
        if re.match(r"^(?:(?:le |la |en )?(?:pause|son|volume|musique|lecture|sourdine)|"
                    r"(?:titre|morceau) (?:suivant|précédent))(?: |$)", texte, re.I):
            raise Refus(_INVALIDE)
    if not texte or len(texte) > 120:
        raise Refus("Précisez le titre, l’artiste, l’album ou la playlist.")
    return action, texte, zone


def suite_musicale(intention, zones):
    """Interpréter une réponse libre seulement après le choix d'une pièce."""
    if intention.get("name") != "MusiqueIci":
        return decoder(intention, zones)
    expression = _champs(intention, {"recherche"})["recherche"]
    expression = re.sub(r"\s*['’]\s*", "'", expression)
    # Certaines réponses au champ libre comprennent aussi le verbe.
    texte = re.sub(r"^(?:je voudrais écouter|je veux écouter|écoute|joue|mets|lance|jouer|mettre|lancer) +",
                   "", expression, flags=re.I)
    cle = _sans_accents(texte)
    if cle in ("annuler", "annule", "stop", "arrete", "quitte", "non", "rien", "laisse tomber"):
        return dict(action="AnnulerChoix", zone=None, valeur="", destination=None)
    if cle in ("joue", "mets", "lance", "jouer", "musique", "la musique", "de la musique",
               "un titre", "un artiste", "un album", "une playlist", "euh", "oui", "s'il te plait"):
        categorie = {"un titre": "Titre", "un artiste": "Artiste", "un album": "Album",
                     "une playlist": "Playlist"}.get(cle, "")
        return dict(action="Choisir", zone=None, valeur=categorie, destination=None)
    for action in ("Pause", "Reprendre", "Arreter", "Info", "Suivant", "Precedent"):
        if any(_sans_accents(" ".join(s.split())) == _sans_accents(expression)
               for s in variantes(action, "", "")):
            return decoder(dict(name=action + "Ici"), zones)
    return decoder(dict(name="MusiqueIci", slots={"recherche": {"value": texte}}), zones)


def decoder(intention, zones):
    """Traduire une demande signée en action, sans accès direct aux sorties.

    La zone vaut None pour la dernière pièce, « * » pour une demande collective
    explicite ou le nom exact d’une pièce toujours affectée à ce foyer.
    """
    pieces = _zones(zones)
    nom = intention.get("name") if isinstance(intention, dict) else None
    if not isinstance(nom, str):
        raise Refus(_INVALIDE)
    zone = destination = None
    attendus = set()
    dedie = False
    if nom.endswith("Ici"):
        action = nom[:-3]
        if action not in COMMANDES and action not in RECHERCHES and action != "Transferer":
            raise Refus(_INVALIDE)
    elif nom.endswith("Partout"):
        action = nom[:-7]
        if action not in _COLLECTIVES:
            raise Refus(_INVALIDE)
        zone = "*"
    elif nom.endswith("Piece"):
        action = nom[:-5]
        if action not in COMMANDES and action not in ("Transferer", "Choisir"):
            raise Refus(_INVALIDE)
        attendus.add("zone")
    else:
        # Les suffixes stables 1.2 restent acceptés pour les foyers qui
        # n’ont pas encore choisi de compiler le modèle 1.3.
        dedie = True
        suffixe = next((s for s in pieces if nom.endswith(s)), None)
        if not suffixe:
            raise Refus(_INCONNUE)
        action = nom[:-len(suffixe)]
        if action not in _ACTIONS and action not in RECHERCHES:
            raise Refus(_INVALIDE)
        zone = pieces[suffixe]
    parametre = ("recherche" if action in RECHERCHES else
                 "niveau" if action == "Volume" else "minutes" if action == "Minuterie" else "")
    if parametre:
        attendus.add(parametre)
    if action == "Transferer":
        attendus.add("destination")
    champs = _champs(intention, attendus, dedie)
    if "zone" in champs:
        zone = _piece(champs["zone"], zones)
    if "destination" in champs:
        destination = _piece(champs["destination"], zones)
        if len(zones) < 2 or zone == destination:
            raise Refus("Choisissez deux pièces distinctes pour le transfert.")
    valeur = champs.get(parametre, "")
    if parametre in ("niveau", "minutes") and not re.fullmatch(r"[0-9]{1,3}", valeur):
        raise Refus("Précisez un nombre entier.")
    if action in RECHERCHES:
        action, valeur, zone = _media(action, valeur, zone, zones)
    if zone == "*" and len(zones) == 1:
        zone = zones[0]
    return dict(action=action, zone=zone, valeur=valeur, destination=destination)


def exemples_commandes(zones):
    """Phrases du panneau d’aide, limitées aux pièces sélectionnées."""
    if not zones:
        return []
    _zones(zones)
    lieu, origine = _lieux(zones[0])[0]
    # Une apostrophe accolée à un champ variable est interdite par ASK.
    # Proposer dans l’aide la formulation explicite qui figure dans le modèle.
    if "l'" in lieu or not origine.endswith(_oral(zones[0])):
        lieu, origine = _lieux(zones[0])[-1]
    exemples = [
        ("Titre", exemple(zones[0])),
        ("Artiste", f"mets {lieu} l'artiste daft punk"),
        ("Ajouter à la file", f"ajoute {lieu} le titre get lucky"),
        ("Titre en cours", f"quel est le titre en cours {lieu}"),
        ("Favori Music Assistant", f"ajoute ce titre aux favoris {lieu}"),
        ("Lecture aléatoire", f"active la lecture aléatoire {lieu}"),
        ("Lecture dans l’ordre", f"désactive la lecture aléatoire {lieu}"),
        ("Répéter le titre", f"répète ce titre {lieu}"),
        ("Répéter la file", f"répète la file {lieu}"),
        ("Sans répétition", f"désactive la répétition {lieu}"),
        ("Couper le son", f"coupe le son {lieu}"),
        ("Rétablir le son", f"remets le son {lieu}"),
        ("Minuterie", f"arrête la musique dans dix minutes {lieu}"),
        ("Annuler la minuterie", f"annule la minuterie {lieu}"),
        ("Dernière pièce", "titre suivant"),
        ("Arrêter la musique", f"arrête la musique {lieu}"),
    ]
    if len(zones) > 1:
        vers = _lieux(zones[1])[0][1]
        if "l'" in vers or not vers.endswith(_oral(zones[1])):
            vers = _lieux(zones[1])[-1][1]
        accord = re.sub(r"^(du |de la |de l'|des )", lambda m: {
            "du ": "le ", "de la ": "la ", "de l'": "l'", "des ": "les "}[m[0]], vers)
        exemples.extend([
            ("Transférer", f"transfère la musique {origine} vers {accord}"),
            ("Toutes les pièces", "joue partout le titre get lucky"),
            ("Arrêt collectif", "arrête la musique partout"),
        ])
    return [dict(action=label, phrase=phrase) for label, phrase in exemples]
