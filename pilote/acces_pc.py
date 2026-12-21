"""Entretenir l’accès du relais au compte Music Assistant déjà associé."""
import base64
import json
import secrets
import time

from connexion_pc import ErreurPC, MusicAssistant, enregistrer_profil


JOUR = 86400
MARGE = 30 * JOUR
PREFIXE = "Studio Maison PC - "


def _service(profil, jeton):
    if not profil["serveur"] or not jeton:
        raise ValueError
    service = MusicAssistant(profil["adresse"], jeton)
    if service.verifier_serveur(profil["serveur"]) != profil["serveur"]:
        raise ValueError
    return service


def _sauver(profil, acces, **donnees):
    nouveau = dict(profil, acces_ma=acces, **donnees)
    enregistrer_profil(nouveau)
    profil.update(nouveau)


def _metadonnees(jeton, nom, compte):
    # MA authentifie le jeton via auth/me. Ces champs servent ensuite au suivi
    # de l’échéance et à la comparaison avec le registre du serveur uniquement.
    _, charge, _ = jeton.split(".")
    champs = json.loads(base64.urlsafe_b64decode(charge + "=" * (-len(charge) % 4)))
    if (champs["sub"] != compte or not compte or champs["token_name"] != nom
            or not nom.startswith(PREFIXE) or champs["is_long_lived"] is not True
            or not isinstance(champs["jti"], str) or not champs["jti"]
            or type(champs["exp"]) is not int):
        raise ValueError
    return {"id": champs["jti"], "nom": nom, "compte": compte, "expiration": champs["exp"]}


def _present(liste, suivi):
    return any(t["token_id"] == suivi["id"] and t["name"] == suivi["nom"]
               and t["user_id"] == suivi["compte"] and t["is_long_lived"] is True
               for t in liste)


def _retirer_ancien(profil, service, liste):
    actuel = profil["acces_ma"].copy()
    ancien = actuel.pop("retrait")
    if (ancien["id"] != actuel["id"] and ancien["nom"] != actuel["nom"]
            and ancien["compte"] == actuel["compte"]
            and ancien["nom"].startswith(PREFIXE) and _present(liste, ancien)):
        service("auth/token/revoke", token_id=ancien["id"])
    _sauver(profil, actuel)


def _entretenir(profil):
    maintenant = int(time.time())
    acces = profil.get("acces_ma", {})
    if "retrait" in acces:
        service = _service(profil, profil["jeton"])
        compte = service("auth/me")["user_id"]
        if (compte != acces["compte"]
                or _metadonnees(profil["jeton"], acces["nom"], compte)["id"] != acces["id"]):
            raise ValueError
        _retirer_ancien(profil, service, service("auth/tokens"))
        acces = profil["acces_ma"]
    if acces.get("expiration", 0) > maintenant + MARGE:
        return False

    tentative = acces.get("tentative")
    if tentative and maintenant < tentative["date"] + JOUR:
        raise ValueError
    service = _service(profil, profil["jeton"])
    compte = service("auth/me")["user_id"]
    if not compte:
        raise ValueError
    if tentative and any(t["name"] == tentative["nom"] for t in service("auth/tokens")):
        # Réponse perdue après création possible. Ne pas en générer un autre
        # et ne jamais révoquer un accès sur son nom seul.
        raise ValueError
    ancien = None
    if "id" in acces:
        ancien = _metadonnees(profil["jeton"], acces["nom"], compte)
        if ancien["id"] != acces["id"] or compte != acces["compte"]:
            raise ValueError

    nom = PREFIXE + secrets.token_hex(8)
    _sauver(profil, dict(acces, tentative={"date": maintenant, "nom": nom}))
    jeton = service("auth/token/create", name=nom)
    nouveau = _service(profil, jeton)
    if nouveau("auth/me")["user_id"] != compte:
        raise ValueError
    suivi = _metadonnees(jeton, nom, compte)
    liste = nouveau("auth/tokens")
    if not _present(liste, suivi) or suivi["expiration"] <= maintenant + MARGE:
        raise ValueError
    if ancien:
        suivi["retrait"] = ancien
    _sauver(profil, suivi, jeton=jeton)
    if ancien:
        _retirer_ancien(profil, nouveau, liste)
    return True


def assurer_acces(profil):
    """Appeler sous le verrou du relais au démarrage puis quotidiennement.

    True après remplacement, False quand le jeton d’intégration est encore
    valable. En cas d’échec, le profil conserve le dernier accès confirmé.
    """
    try:
        return _entretenir(profil)
    except (ErreurPC, OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise ErreurPC("Vérifiez l’autorisation du relais dans Music Assistant.") from None
