"""Données locales facultatives, séparées du profil du superviseur en cours."""
import json
import re
import secrets

from connexion_pc import ErreurPC, _dpapi, charger_profil, dossier_pc
from lambda_function import Refus
from memoire_pc import _empreinte
from raccourcis_pc import _cle, decrire_raccourcis, nom_intention


def portee(profil):
    liens = [profil.get(cle) for cle in ("serveur", "skill", "qobuz")]
    if not all(isinstance(s, str) and s for s in liens):
        raise Refus("Associez ce foyer avant de poursuivre.")
    return _empreinte(*liens)


def verifier(profil):
    courant = charger_profil()
    if (portee(courant) != portee(profil) or any(
            courant.get(k) != profil.get(k) for k in ("adresse", "compte", "pieces", "natif", "raccourcis"))):
        raise Refus("Le foyer a changé. Actualisez la page.")


def fichier(profil, nom):
    if nom not in ("routines", "smart-home"):
        raise ValueError
    return dossier_pc() / f"{nom}-{portee(profil)}.dpapi"


def lire(profil, nom):
    chemin = fichier(profil, nom)
    if not chemin.is_file():
        return None
    data = json.loads(_dpapi(chemin.read_bytes(), False))
    if data["foyer"] != portee(profil) or data["type"] != nom:
        raise Refus("La configuration locale ne correspond pas à ce foyer.")
    for k, valeur in (("amazon", profil.get("compte")), ("ma", (profil.get("acces_ma") or {}).get("compte"))):
        if data.get(k) and data[k] != _empreinte(valeur):
            raise Refus("Le compte associé a changé. Vérifiez la configuration du foyer.")
    return data["contenu"]


def sauver(profil, nom, contenu):
    verifier(profil)
    chemin = fichier(profil, nom)
    data = dict(foyer=portee(profil), type=nom, contenu=contenu)
    for k, valeur in (("amazon", profil.get("compte")), ("ma", (profil.get("acces_ma") or {}).get("compte"))):
        if valeur:
            data[k] = _empreinte(valeur)
    part = chemin.with_suffix("." + secrets.token_hex(8) + ".part")
    try:
        part.write_bytes(_dpapi(json.dumps(data).encode(), True))
        part.replace(chemin)
    finally:
        part.unlink(missing_ok=True)


def raccourcis_bureau(profil):
    lignes = decrire_raccourcis(profil)
    if not lignes:
        return []
    try:
        marques = lire(profil, "routines") or {}
    except (OSError, ValueError, ErreurPC, Refus, TypeError, KeyError):
        marques = {}
    return [dict(ligne, declencheur=marques.get(nom_intention(ligne), "") if ligne["actif"] else "")
            for ligne in lignes]


def suivre_routine(profil, requete):
    from memoire_pc import _verrou
    with _verrou(dossier_pc() / "routines.lock") as libre:
        if not libre:
            raise Refus("L’assistant de routines est occupé. Réessayez.")
        actives = {r["phrase"]: nom_intention(r) for r in decrire_raccourcis(profil) if r["actif"]}
        phrase = requete.get("phrase")
        if not isinstance(phrase, str) or phrase not in actives:
            raise Refus("Synchronisez ce raccourci avant de préparer une routine.")
        valeur = requete.get("declencheur")
        if not isinstance(valeur, str) or (valeur and not valeur.isprintable()):
            raise Refus("Vérifiez la phrase de déclenchement.")
        marques = {k: v for k, v in (lire(profil, "routines") or {}).items() if k in actives.values()}
        identifiant = actives[phrase]
        marques.pop(identifiant, None)
        if valeur:
            texte = " ".join(valeur.lower().replace("’", "'").split())
            if (not 1 <= len(texte) <= 60 or not re.fullmatch(r"[a-zà-öø-ÿœ]+(?:[ '-][a-zà-öø-ÿœ]+)*", texte)
                    or "alexa" in _cle(texte).split()):
                raise Refus("Choisissez une phrase de 1 à 60 lettres sans le mot Alexa.")
            if any(_cle(texte) == _cle(t) for t in marques.values()):
                raise Refus("Cette phrase est déjà suivie pour une autre routine.")
            marques[identifiant] = texte
        sauver(profil, "routines", marques)
        return dict(ok=True, message="Suivi mis à jour sur ce PC. Aucune routine Amazon modifiée.",
                    raccourcis=raccourcis_bureau(profil))
