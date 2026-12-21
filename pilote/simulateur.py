"""Simulateur local. Lancer avec Python 3.11+ depuis la racine du dépôt."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import webbrowser

from simulation import Simulation


FICHIERS = {
    "/": ("simulateur.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/foyer.html": ("foyer.html", "text/html"),
    "/foyer.js": ("foyer.js", "text/javascript"),
    "/foyer.css": ("foyer.css", "text/css"),
    "/fr-FR.json": ("fr-FR.json", "application/json"),
    "/ALEXA.md": ("../ALEXA.md", "text/plain"),
    "/DEVIALET.md": ("../DEVIALET.md", "text/plain"),
}


class Serveur(HTTPServer):
    """Un seul foyer fictif, commandes traitées l'une après l'autre."""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Interface)
        self.hote = f"127.0.0.1:{self.server_port}"
        self.url = "http://" + self.hote
        self.simulation = Simulation()

    def get_request(self):
        connexion, adresse = super().get_request()
        connexion.settimeout(2)
        return connexion, adresse


class Interface(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Les commandes saisies ne doivent pas apparaître dans les journaux.
        pass

    def repondre(self, code, corps=b"", mime="text/plain"):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(corps)

    def json(self, resultat):
        self.repondre(200, json.dumps(resultat, ensure_ascii=False).encode(), "application/json")

    def do_GET(self):
        if self.headers.get("Host") != self.server.hote:
            return self.repondre(403)
        if self.path == "/etat":
            return self.json(self.server.simulation.run(""))
        if self.path not in FICHIERS:
            return self.repondre(404)
        nom, mime = FICHIERS[self.path]
        # Seuls les chemins constants ci-dessus sont servis. Aucun profil n’est envoyé au serveur.
        try:
            contenu = (Path(__file__).parent / nom).read_bytes()
        except OSError:
            return self.repondre(404)
        self.repondre(200, contenu, mime)

    def do_POST(self):
        if (self.headers.get("Host") != self.server.hote
                or self.headers.get("Origin") != self.server.url):
            return self.repondre(403)
        if self.path not in ("/commande", "/reset"):
            return self.repondre(404)
        if self.headers.get_content_type() != "application/json":
            return self.repondre(415)
        try:
            taille = int(self.headers.get("Content-Length", "0"))
            if not 0 < taille <= 2048:
                return self.repondre(413)
            message = json.loads(self.rfile.read(taille))
        except (ValueError, RecursionError, TimeoutError):
            return self.repondre(400)
        if not isinstance(message, dict):
            return self.repondre(400)
        if self.path == "/reset":
            self.server.simulation = Simulation()
            return self.json(self.server.simulation.run(""))
        phrase = message.get("phrase")
        if not isinstance(phrase, str) or not 1 <= len(phrase.strip()) <= 240:
            return self.repondre(400)
        self.json(self.server.simulation.run(phrase.strip()))


def demo():
    simulation = Simulation()
    for phrase in ("Joue au salon l’artiste Nina Simone",
                   "Passe au titre suivant au salon",
                   "Transfère la musique dans la cuisine",
                   "Baisse le son dans la cuisine",
                   "Règle le volume de la cuisine à 90 pour cent"):
        resultat = simulation.run(phrase)
        print(f"\n> {phrase}\n{resultat['reply']}")
        for zone, etat in resultat["rooms"].items():
            print(f"  {zone}  {etat['volume']} %  {etat['title'] or 'Au repos'}")


def main():
    parser = argparse.ArgumentParser(description="Simuler un salon et une cuisine sans matériel.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--demo", action="store_true", help="lire un scénario dans le terminal")
    modes.add_argument("--foyer", action="store_true", help="ouvrir la configuration d’un foyer")
    parser.add_argument("--sans-navigateur", action="store_true", help="ouvrir le lien manuellement")
    options = parser.parse_args()
    if options.demo:
        demo()
        return
    with Serveur() as serveur:
        url = serveur.url + ("/foyer.html" if options.foyer else "/")
        print("Studio maison • " + ("Configuration du foyer" if options.foyer else "Simulation locale sans son"))
        print(f"Ouvrez {url} sur cet ordinateur.", flush=True)
        print("Pour arrêter, revenez ici et appuyez sur Ctrl+C.")
        if not options.sans_navigateur:
            webbrowser.open(url)
        try:
            serveur.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
