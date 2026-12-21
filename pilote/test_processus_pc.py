"""Essais du groupe Windows avec des processus Python fictifs uniquement."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

from processus_pc import groupe_processus


@unittest.skipUnless(os.name == "nt", "Les groupes de processus nécessitent Windows")
class TestGroupeProcessus(unittest.TestCase):
    def enfant(self):
        processus = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(10)"],
                                     creationflags=subprocess.CREATE_NO_WINDOW)
        self.addCleanup(processus.wait, 5)
        self.addCleanup(processus.terminate)
        return processus

    def test_seuls_les_enfants_rattaches_sont_arretes(self):
        temoin = self.enfant()
        with groupe_processus() as rattacher:
            enfants = [self.enfant(), self.enfant()]
            for enfant in enfants:
                rattacher(enfant)
                self.assertIsNone(enfant.poll())
            with self.assertRaises(OSError):
                rattacher(temoin.pid)
        for enfant in enfants:
            self.assertIsNotNone(enfant.wait(timeout=4))
        with self.assertRaises(OSError):
            rattacher(temoin)
        self.assertIsNone(temoin.poll())

    def test_fin_brutale_du_lanceur(self):
        # Le petit-fils hérite de la sortie standard. Sans fermeture automatique,
        # sa sortie garderait le tube ouvert après la disparition du lanceur.
        lanceur = """
import os, subprocess, sys
from processus_pc import groupe_processus
with groupe_processus() as rattacher:
    enfant = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(8); print('orphelin')"],
                              stdout=sys.stdout)
    rattacher(enfant)
    print("rattache", flush=True)
    os._exit(0)
"""
        resultat = subprocess.run([sys.executable, "-B", "-c", lanceur],
                                  cwd=Path(__file__).parent, capture_output=True, timeout=5,
                                  creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        self.assertEqual(resultat.stdout.strip(), b"rattache")
