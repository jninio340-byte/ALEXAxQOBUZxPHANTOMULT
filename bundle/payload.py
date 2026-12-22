"""Construire l'archive privée de l'application à partir de sources contrôlées."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
CACHE = Path(os.environ["LOCALAPPDATA"]) / "StudioMaisonBuild"
SORTIE = ICI / "obj"
PYTHON = "3.14.11"
NODE = "24.24.0"

# Python.org, release 3.14.11, Windows embeddable package (64-bit).
# Node.js, https://nodejs.org/dist/v24.24.0/SHASUMS256.txt. Pour les deux
# projets GitHub, les empreintes des releases reprises par le kit Windows.
ARCHIVES = {
    "python": (
        f"https://www.python.org/ftp/python/{PYTHON}/python-{PYTHON}-embed-amd64.zip",
        "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"),
    "node": (
        f"https://nodejs.org/dist/v{NODE}/node-v{NODE}-win-x64.zip",
        "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc"),
    "cloudflared": (
        "https://github.com/cloudflare/cloudflared/releases/download/2026.12.2/cloudflared-windows-amd64.exe",
        "6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264"),
    "cloudflared-LICENSE.txt": (
        "https://raw.githubusercontent.com/cloudflare/cloudflared/2026.12.2/LICENSE",
        "58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd"),
    "sendspin": (
        "https://github.com/Sendspin/sendspin-cpp-cli/releases/download/v1.0.1/sendspin-cli-1.0.1-windows-x86_64.zip",
        "406d75cb94ee6727a52196a74a5d8ada71f478c8445c7746317c6a744ff4fa4b"),
}
PROJETS = ("outils", "pc")
PAQUETS = ("package.json", "package-lock.json")
# Liste fermée. Ne jamais archiver le dossier de travail, les profils du
# développeur, une installation existante, les journaux ou la VM.
SOURCES = {
    "pilote": (
        "acces_pc.py", "alexa_console.py", "alexa_pc.py", "assistant_alexa.py", "bureau.py",
        "connexion_pc.py", "console_pc.py", "controle_pc.py", "lambda_function.py",
        "pieces_pc.py", "tunnel_pc.py", "processus_pc.py", "sendspin_pc.py", "simulateur.py", "simulation.py",
        "zones_ha.py", "modele_pieces.py", "groupes_pc.py",
        "commandes_pc.py", "lexique_pc.py", "memoire_pc.py", "options_pc.py",
        "dialogue_pc.py", "interruption_pc.py", "raccourcis_pc.py",
        "preuve_alexa.py", "installation_alexa.py", "foyer_prive.py", "smart_home.py",
        "scripts_ha.py", "ecoute_ha.py", "evenements_ha.js",
        "testeur_vocal.py", "transfert_pc.py",
        "surveillance_pc.py", "fr-FR.json", "relais_pc.js", "app.js", "simulateur.html",
        "style.css", "foyer.css", "foyer.html", "foyer.js"),
    "windows": (
        "Demarrage-Alexa.ps1", "Installer-Sendspin.ps1", "Preparer-Foyer.ps1",
        "Reprendre-Studio.ps1", "Studio-Maison.ps1"),
    "docs": ("bureau.png", "installation.png", "sortie-windows.png", "reglages.png",
             "pieces.png", "tunnel.png", "bilan.png", "lecteur.png",
             "multiroom.png", "commandes-alexa.png", "import-ha.png",
             "test-vocal.png", "options-lecture.png", "conversation.png",
             "raccourcis.png", "ecoute-locale.png", "installation-alexa.png",
             "gestion-alexa.png", "routine.png", "smart-home.png", "liaison-alexa.png"),
    "": ("BUREAU.md", "ALEXA-PC.md", "ALEXA.md", "DEVIALET.md", "INSTALLATION.md", "README.md", "LIRE-AVANT.txt"),
}


def empreinte(fichier):
    with fichier.open("rb") as flux:
        return file_digest(flux, "sha256").hexdigest()


def recuperer(nom):
    url, attendu = ARCHIVES[nom]
    chemin = CACHE / "downloads" / (nom if nom.endswith(".txt") else url.rsplit("/", 1)[1])
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.is_file() and empreinte(chemin) == attendu:
        return chemin
    print("Téléchargement vérifié de", nom, flush=True)
    temp = chemin.with_name(uuid4().hex + ".part")
    try:
        with urlopen(url, timeout=180) as source, temp.open("xb") as fichier:
            shutil.copyfileobj(source, fichier)
        if empreinte(temp) != attendu:
            raise ValueError(f"Empreinte invalide pour {nom}.")
        temp.replace(chemin)
        return chemin
    finally:
        temp.unlink(missing_ok=True)


def verifier_nom(nom):
    # Même règle Windows avant extraction et avant ajout au manifeste.
    chemin = PurePosixPath(nom)
    if (not chemin.parts or chemin.is_absolute() or str(chemin) != nom or not nom.isprintable()
            or any(c in nom for c in '\\:*?"<>|') or any(
                p == ".." or p.endswith((" ", ".")) or os.path.isreserved(p)
                for p in chemin.parts)):
        raise ValueError(f"Chemin de distribution invalide : {nom!r}")


def extraire(archives, racine):
    py = racine / "python"
    py.mkdir()
    with ZipFile(archives["python"]) as zip_py:
        for entree in zip_py.namelist():
            verifier_nom(entree)
            zip_py.extract(entree, py)
    (py / "python314._pth").write_text("python314.zip\n.\n../../pilote\n", encoding="ascii")
    node = racine / "node"
    node.mkdir()
    with ZipFile(archives["node"]) as zip_node:
        for nom in ("node.exe", "LICENSE"):
            (node / nom).write_bytes(zip_node.read(f"node-v{NODE}-win-x64/{nom}"))
    spin = racine / "alexa" / "sendspin"
    spin.mkdir(parents=True)
    with ZipFile(archives["sendspin"]) as zip_spin:
        for nom in ("sendspin-cli.exe", "LICENSE", "BUILD-INFO.txt", "contributors.md"):
            (spin / nom).write_bytes(zip_spin.read(f"sendspin-cli-1.0.1-windows-x86_64/{nom}"))
    pc = racine / "alexa" / "pc"
    pc.mkdir()
    shutil.copyfile(archives["cloudflared"], pc / "cloudflared.exe")
    shutil.copyfile(archives["cloudflared-LICENSE.txt"], pc / "cloudflared-LICENSE.txt")


def installer_npm(racine, projet):
    npm = shutil.which("npm.cmd")
    if not npm:
        raise RuntimeError("Node.js avec npm est requis sur le PC de compilation.")
    dossier = racine / "alexa" / projet
    dossier.mkdir(exist_ok=True)
    for nom in PAQUETS:
        shutil.copyfile(ICI / "dependencies" / projet / nom, dossier / nom)
    lock = json.loads((dossier / "package-lock.json").read_bytes())
    for nom, paquet in lock["packages"].items():
        if nom and (not paquet.get("resolved", "").startswith("https://registry.npmjs.org/")
                    or not paquet.get("integrity", "").startswith("sha512-")):
            raise ValueError(f"Dépendance npm non vérifiée : {nom}")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("NPM_", "NODE_", "AWS_", "ASK_"))}
    env.update(NPM_CONFIG_CACHE=str(CACHE / "npm-cache"),
               NPM_CONFIG_REGISTRY="https://registry.npmjs.org/",
               NPM_CONFIG_USERCONFIG=str(racine / "user-empty.ini"),
               NPM_CONFIG_GLOBALCONFIG=str(racine / "global-empty.ini"),
               NPM_CONFIG_UPDATE_NOTIFIER="false")
    subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--prefer-offline",
                    "--no-bin-links", "--loglevel=error"], check=True, cwd=dossier, env=env)


def distribuable(relatif):
    if "node_modules" not in relatif.parts:
        return True
    if relatif.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")):
        return True
    if set(relatif.parts) & {"dist-es", "dist-types", "__tests__", "tests", "test",
                            "fixtures", "coverage", ".bin", ".github", "examples", "spec"}:
        return False
    return (not relatif.name.startswith(".") and
            relatif.suffix.lower() not in {".ts", ".map", ".md", ".flow", ".yml", ".yaml", ".exe",
                                           ".pem", ".key", ".ps1", ".cmd", ".pfx", ".log"})


def ajouter(archive, nom, contenu, manifeste):
    verifier_nom(nom)
    if nom.casefold() in manifeste:
        raise ValueError(f"Chemin en double : {nom}")
    entree = ZipInfo(nom, (2026, 1, 1, 0, 0, 0))
    entree.create_system = 0
    entree.external_attr = 0x20
    archive.writestr(entree, contenu, compress_type=ZIP_DEFLATED, compresslevel=5)
    manifeste[nom.casefold()] = f"{sha256(contenu).hexdigest()}  {nom}\n"


def preparer():
    CACHE.mkdir(parents=True, exist_ok=True)
    source = sha256(Path(__file__).read_bytes())
    for projet in PROJETS:
        for nom in PAQUETS:
            source.update((ICI / "dependencies" / projet / nom).read_bytes())
    cache = CACHE / ("runtime-" + source.hexdigest()[:16] + ".zip")
    index = cache.with_suffix(".json")
    if cache.exists() and index.exists():
        info = json.loads(index.read_bytes())
        if empreinte(cache) == info["sha256"]:
            return cache, info["fichiers"]
    print("Préparation des dépendances de Studio Maison…", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        archives = dict(zip(ARCHIVES, pool.map(recuperer, ARCHIVES)))
    with TemporaryDirectory(prefix="ci-", dir=CACHE) as temp:
        racine = Path(temp) / "runtime"
        racine.mkdir()
        extraire(archives, racine)
        for projet in PROJETS:
            installer_npm(racine, projet)
        manifeste = {}
        fichier = Path(temp) / "runtime.zip"
        with ZipFile(fichier, "x") as archive:
            for item in sorted(racine.rglob("*")):
                relatif = item.relative_to(racine)
                if item.is_symlink() or item.is_junction():
                    raise ValueError(f"Lien non autorisé : {relatif}")
                if item.is_file() and distribuable(relatif):
                    ajouter(archive, "runtime/" + relatif.as_posix(), item.read_bytes(), manifeste)
        fichier.replace(cache)
        index.write_text(json.dumps({"sha256": empreinte(cache), "fichiers": manifeste}), encoding="utf-8")
    return cache, manifeste


def assembler(cache, manifeste):
    SORTIE.mkdir(exist_ok=True)
    dest = SORTIE / "payload.zip"
    temporaire = SORTIE / (uuid4().hex + ".part")
    try:
        shutil.copyfile(cache, temporaire)
        with ZipFile(temporaire, "a") as archive:
            for sous_dossier, noms in SOURCES.items():
                for fichier in noms:
                    relatif = Path(sous_dossier) / fichier
                    chemin = RACINE / relatif
                    if chemin.resolve() != chemin or not chemin.is_file():
                        raise ValueError(f"Fichier absent ou redirigé : {relatif}")
                    ajouter(archive, relatif.as_posix(), chemin.read_bytes(), manifeste)
            lignes = "".join(manifeste[nom] for nom in sorted(manifeste))
            ajouter(archive, "manifest.sha256", lignes.encode("utf-8"), manifeste)
        temporaire.replace(dest)
    finally:
        temporaire.unlink(missing_ok=True)
    print(f"{dest} • {len(manifeste)} fichiers • {dest.stat().st_size / 2**20:.1f} Mio")


if __name__ == "__main__":
    if sys.version_info < (3, 13) or os.name != "nt":
        raise SystemExit("Compilateur Windows uniquement avec Python 3.13 ou supérieur.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true")
    options = parser.parse_args()
    chemin, fichiers = preparer()
    print(f"Dépendances vérifiées • {len(fichiers)} fichiers • {chemin.stat().st_size / 2**20:.1f} Mio")
    if not options.prepare_only:
        assembler(chemin, fichiers)
