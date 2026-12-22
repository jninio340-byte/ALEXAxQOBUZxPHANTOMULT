"""Reconnaître uniquement les brouillons créés sur ce PC par l’assistant."""
import hashlib
import json
import re
import secrets

from connexion_pc import ErreurPC, _dpapi, dossier_pc


def _chemin(skill):
    if not isinstance(skill, str) or not re.fullmatch(r"amzn1\.ask\.skill\.[a-zA-Z0-9-]{1,230}", skill):
        raise ErreurPC("Vérifiez l’identifiant de la skill.")
    return dossier_pc() / ("creation-" + hashlib.sha256(skill.encode()).hexdigest() + ".dpapi")


def creation_locale(skill, vendor=None):
    """Un nom et une URL vide ne suffisent jamais à autoriser une prise en charge."""
    try:
        info = json.loads(_dpapi(_chemin(skill).read_bytes(), False))
        return (info["skill"] == skill and isinstance(info["vendor"], str) and bool(info["vendor"])
                and (vendor is None or info["vendor"] == vendor))
    except (OSError, KeyError, TypeError, ValueError, ErreurPC):
        return False


def enregistrer_creation(skill, vendor):
    chemin = _chemin(skill)
    if not isinstance(vendor, str) or not vendor.strip() or len(vendor) > 256:
        raise ErreurPC("Le compte développeur n’est pas identifié.")
    if chemin.exists() and not creation_locale(skill, vendor):
        raise ErreurPC("La preuve de création appartient à un autre compte ou est illisible.")
    brouillon = chemin.with_suffix("." + secrets.token_hex(8) + ".part")
    try:
        brouillon.write_bytes(_dpapi(json.dumps(dict(skill=skill, vendor=vendor)).encode(), True))
        brouillon.replace(chemin)
    finally:
        brouillon.unlink(missing_ok=True)
