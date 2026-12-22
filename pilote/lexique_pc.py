"""Vocabulaire de la skill Windows, sans modifier le modèle historique Lambda.

Les demandes de musique utilisent un seul champ libre par exemple. Les commandes
de transport et de volume partagent un vocabulaire fermé des pièces du foyer.
"""

RECHERCHES = {
    "Titre": ("le titre", "la chanson", "le morceau"),
    "Artiste": ("l'artiste", "de la musique de", "du", "de"),
    "Album": ("l'album",),
    "Playlist": ("la playlist", "ma playlist", "la liste de lecture"),
    "Musique": ("",),
    "Ajouter": ("le titre", "la chanson", "le morceau"),
}

# {lieu} devient par exemple « au salon » ou « sur la terrasse ».
# {origine} devient « du salon » ou « de la terrasse ».
COMMANDES = {
    "Pause": (
        "pause {lieu}", "mets en pause {lieu}", "mettre en pause {lieu}",
        "mets la musique en pause {lieu}", "mettre la musique en pause {lieu}",
        "peux-tu mettre la musique {origine} en pause", "fais une pause {lieu}",
        "mets la musique {origine} en pause",
    ),
    "Arreter": (
        "arrête la musique {lieu}", "arrêter la musique {lieu}", "stop {lieu}",
        "arrête la lecture {lieu}", "arrêter la lecture {lieu}", "stoppe la musique {lieu}",
        "coupe la musique {lieu}", "couper la musique {lieu}", "arrête {lieu}",
        "stoppe la lecture {lieu}", "arrête la musique {origine}",
    ),
    "Reprendre": (
        "reprends la musique {lieu}", "reprendre la musique {lieu}",
        "reprends la lecture {lieu}", "reprendre la lecture {lieu}", "reprends {lieu}",
        "reprendre {lieu}", "continue la lecture {lieu}", "relance la musique {lieu}",
        "continue la musique {lieu}", "reprends {lieu} s'il te plaît", "reprends la musique {origine}",
        "allume la musique {lieu}", "redémarre la musique {lieu}",
    ),
    "Suivant": (
        "passe au titre suivant {lieu}", "passer au titre suivant {lieu}",
        "passer à la chanson suivante {lieu}", "passe à la chanson suivante {lieu}",
        "titre suivant {lieu}", "piste suivante {lieu}", "morceau suivant {lieu}",
        "chanson suivante {lieu}", "passe au morceau suivant {lieu}", "suivant {lieu}",
    ),
    "Precedent": (
        "passe au titre précédent {lieu}", "passer au titre précédent {lieu}",
        "passer à la chanson précédente {lieu}", "passe à la chanson précédente {lieu}",
        "titre précédent {lieu}", "piste précédente {lieu}", "morceau précédent {lieu}",
        "chanson précédente {lieu}", "passe au morceau précédent {lieu}",
        "reviens au titre précédent {lieu}", "précédent {lieu}",
    ),
    "Volume": (
        "règle le volume {origine} à {niveau} pour cent", "règle le volume {origine} à {niveau}",
        "régler le volume {origine} à {niveau} pour cent", "régler le volume {origine} à {niveau}",
        "mets le volume {origine} à {niveau} pour cent", "mets le volume {origine} à {niveau}",
        "mettre le volume {origine} à {niveau} pour cent", "mettre le volume {origine} à {niveau}",
        "volume {origine} à {niveau} pour cent", "mets le son {origine} à {niveau} pour cent",
        "mets le volume à {niveau} pour cent {lieu}", "volume à {niveau} {lieu}",
    ),
    "Monter": (
        "monte le volume {origine}", "monter le volume {origine}", "augmente le volume {origine}",
        "augmenter le volume {origine}", "monte le son {lieu}", "monter le son {lieu}",
        "plus fort {lieu}", "augmente le son {lieu}", "monte le volume {lieu}",
    ),
    "Baisser": (
        "baisse le volume {origine}", "baisser le volume {origine}", "diminue le volume {origine}",
        "diminuer le volume {origine}", "baisse le son {lieu}", "baisser le son {lieu}",
        "moins fort {lieu}", "diminue le son {lieu}", "baisse le volume {lieu}",
    ),
    "Muet": (
        "coupe le son {lieu}", "couper le son {lieu}", "mets en sourdine {lieu}",
        "coupe le son {origine}", "mets le son {origine} en sourdine", "sourdine {lieu}",
    ),
    "Son": (
        "remets le son {lieu}", "rétablis le son {lieu}", "remets le son {origine}",
        "désactive la sourdine {lieu}", "réactive le son {lieu}",
    ),
    "Aleatoire": (
        "active la lecture aléatoire {lieu}", "active le mode aléatoire {lieu}",
        "mélange la file {lieu}", "lecture aléatoire {lieu}",
    ),
    "Ordre": (
        "désactive la lecture aléatoire {lieu}", "désactive le mode aléatoire {lieu}",
        "remets la lecture dans l'ordre {lieu}", "arrête la lecture aléatoire {lieu}",
    ),
    "RepeterTitre": (
        "répète ce titre {lieu}", "répète le titre {lieu}", "répète cette chanson {lieu}",
        "joue ce morceau en boucle {lieu}", "répète ce morceau {lieu}",
    ),
    "RepeterFile": (
        "répète la file {lieu}", "répète la liste de lecture {lieu}", "répète la playlist {lieu}",
        "répète l'album {lieu}", "répète tout {lieu}", "lecture en boucle {lieu}",
    ),
    "FinRepetition": (
        "arrête la répétition {lieu}", "désactive la répétition {lieu}", "ne répète plus {lieu}",
        "arrête la lecture en boucle {lieu}",
    ),
    "Info": (
        "quel est le titre en cours {lieu}", "quel est ce morceau {lieu}", "quel est ce titre {lieu}",
        "qui chante cette chanson {lieu}", "qui chante {lieu}", "qu'est-ce qui joue {lieu}",
        "quel morceau est en cours {lieu}", "quelle chanson passe {lieu}",
    ),
    "Favori": (
        "ajoute ce titre aux favoris {lieu}", "ajoute ce titre à mes favoris {lieu}",
        "ajoute cette chanson aux favoris {lieu}", "ajoute le morceau {origine} à mes favoris",
    ),
    "Minuterie": (
        "arrête la musique dans {minutes} minutes {lieu}", "arrête la musique {lieu} dans {minutes} minutes",
        "arrête la musique {lieu} dans {minutes} minute", "programme un arrêt dans {minutes} minutes {lieu}",
        "minuterie de {minutes} minutes {lieu}", "coupe la musique dans {minutes} minutes {lieu}",
    ),
    "AnnulerMinuterie": (
        "annule la minuterie {lieu}", "annule la minuterie {origine}", "annule l'arrêt programmé {lieu}",
        "supprime la minuterie {lieu}",
    ),
}


def recherches(action, lieu):
    """Garder la requête libre en fin d’exemple, avec une amorce verbale."""
    if action == "Ajouter":
        for verbe in ("ajoute", "ajouter", "mets dans la file", "ajoute à la file"):
            for objet in RECHERCHES[action]:
                yield f"{verbe} {lieu} {objet} {{recherche}}"
        return
    for verbe in ("joue", "mets", "lance", "jouer", "mettre", "lancer"):
        for objet in RECHERCHES[action]:
            if objet in ("du", "de") and verbe not in ("mets", "joue"):
                continue
            yield f"{verbe} {lieu} {objet} {{recherche}}"
    if action == "Artiste":
        yield f"je voudrais écouter {lieu} l'artiste {{recherche}}"


def variantes(action, lieu, origine):
    for phrase in COMMANDES[action]:
        # Sans lieu, « stop » est réservé au dialogue Alexa. Pour couper la
        # lecture, il faut une vraie demande d’arrêt de musique.
        texte = phrase.replace("{lieu}", lieu).replace("{origine}", origine)
        if texte.strip() not in ("stop", "arrête"):
            yield texte
