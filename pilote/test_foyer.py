"""Vérifier l’assistant sur la boucle locale avec le serveur du projet."""
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
import unittest

from simulateur import Serveur


class TestFoyer(unittest.TestCase):
    def setUp(self):
        self.serveur = Serveur()
        self.addCleanup(self.serveur.server_close)
        service = Thread(target=self.serveur.serve_forever, args=(0.02,), daemon=True)
        service.start()
        self.addCleanup(service.join, 2)
        self.addCleanup(self.serveur.shutdown)

    def lire(self, chemin, methode="GET", **headers):
        client = HTTPConnection(self.serveur.hote, timeout=3)
        try:
            client.request(methode, chemin, headers=headers)
            reponse = client.getresponse()
            return reponse.status, reponse.getheader("Content-Type"), reponse.read()
        finally:
            client.close()

    def test_pages_et_guides_de_la_copie(self):
        self.assertEqual(self.serveur.server_address[0], "127.0.0.1")
        base = Path(__file__).parent
        for nom, mime in (("foyer.html", "text/html"), ("foyer.js", "text/javascript"),
                          ("foyer.css", "text/css"), ("fr-FR.json", "application/json"),
                          ("ALEXA.md", "text/plain"), ("DEVIALET.md", "text/plain")):
            with self.subTest(nom=nom):
                code, type_recu, contenu = self.lire("/" + nom)
                self.assertEqual(code, 200)
                self.assertEqual(type_recu, mime + "; charset=utf-8")
                dossier = base.parent if nom.endswith(".md") else base
                self.assertEqual(contenu, (dossier / nom).read_bytes())
        self.assertIn(b"Simulateur audio", self.lire("/")[2])

    def test_pas_de_lecture_ni_de_depot_de_profils(self):
        for chemin in ("/studio-maison-profil-1.json", "/../README.md", "/lambda_function.py",
                       "/.env", "/foyer.html?nom=exemple"):
            self.assertEqual(self.lire(chemin)[0], 404)
        self.assertEqual(self.lire("/foyer.html", Host="example.invalid")[0], 403)
        self.assertEqual(self.lire("/foyer.html", "POST", Origin=self.serveur.url)[0], 404)
