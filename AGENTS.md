# Consignes pour ce dépôt

Ce projet pilote deux zones audio en français. Le salon représente la paire de Phantom Ultimate 108 dB et la cuisine la 98 dB. Les noms et les identifiants du guide sont des exemples.

- Avant une reprise, lire le [journal du README](README.md#journal-des-changements) et vérifier la branche, le dernier commit et les modifications locales. Consulter [CONTRIBUTING.md](CONTRIBUTING.md) pour passer d’un PC à l’autre.
- Préserver les changements de l’autre session. Pour deux tâches simultanées, privilégier deux branches distinctes. Si la tâche comporte une publication, vérifier ensuite le commit distant et transmettre son identifiant.
- Pour chaque évolution, expliquer dans le journal du README le changement, sa raison, son effet et les vérifications. Actualiser [INSTALLATION.md](INSTALLATION.md) si les réglages, les prérequis ou les manipulations changent.
- Garder cohérents les noms d’intentions et les paramètres entre `pilote/fr-FR.json`, `pilote/lambda_function.py` et `pilote/test_pilote.py`. Préserver les contrôles de volume et le cloisonnement des foyers.
- Lancer `python3 -B -m unittest discover -s pilote -v` depuis la racine après modification. Distinguer les tests simulés, les essais de la console Amazon et les essais sur enceintes. Indiquer ce qui reste à vérifier.
- Pour les changements du lanceur Windows, exécuter aussi `windows/Tests-Machine.ps1` et `windows/Tests-Connexion.ps1` avec PowerShell. Ces deux scripts simulent les opérations sans installer de logiciel.
- Pour le [relais PC](ALEXA-PC.md), exécuter aussi les tests Node du guide. Préserver la vérification des requêtes Amazon, la destination Sendspin unique, la source Qobuz et le plafond du lecteur. Un seul PC doit gérer la destination d’une skill à la fois.
- Pour le mode automatique, lancer aussi `windows/Tests-Demarrage.ps1` et `windows/Tests-Reprise.ps1`. Distinguer une tâche installée, son exécution réelle, le routage validé par Amazon et les essais de durée avec horloge simulée.
- Pour l’application Windows, suivre les [contrôles du bureau](BUREAU.md#vérification-et-compilation-pour-le-développement), lancer `windows/Tests-Preparer-Foyer.ps1` et vérifier la distribution finale avec `bundle/verifier.ps1 -ComparerSources`. Les fichiers publiés sont l’EXE et son empreinte. Les profils et caches de compilation restent hors de Git.
- Lors d’un passage entre PC, indiquer la branche, le commit vérifié sur GitHub, les tests effectués et la prochaine étape. Si la publication passe par le connecteur GitHub, récupérer ensuite le commit distant avec Git et vérifier que la copie locale correspond à la version publiée.
- N’utiliser que des données fictives dans les exemples et les tests. Ne jamais déposer de secrets, de journaux réels ou de sauvegardes du foyer dans Git. L’archive ZIP initiale est un instantané. Modifier les sources courantes dans `pilote/`.
