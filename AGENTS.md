# Consignes pour ce dépôt

Ce projet pilote deux zones audio en français. Le salon représente la paire de Phantom Ultimate 108 dB et la cuisine la 98 dB. Les noms et les identifiants du guide sont des exemples.

- Avant une reprise, lire le [journal du README](README.md#journal-des-changements) et vérifier la branche, le dernier commit et les modifications locales. Consulter [CONTRIBUTING.md](CONTRIBUTING.md) pour passer d’un PC à l’autre.
- Préserver les changements de l’autre session. Pour deux tâches simultanées, privilégier deux branches distinctes. Si la tâche comporte une publication, vérifier ensuite le commit distant et transmettre son identifiant.
- Pour chaque évolution, expliquer dans le journal du README le changement, sa raison, son effet et les vérifications. Actualiser [INSTALLATION.md](INSTALLATION.md) si les réglages, les prérequis ou les manipulations changent.
- Garder cohérents les noms d’intentions et les paramètres entre `pilote/fr-FR.json`, `pilote/lambda_function.py` et `pilote/test_pilote.py`. Préserver les contrôles de volume et le cloisonnement des foyers.
- Lancer `python3 -B -m unittest discover -s pilote -v` depuis la racine après modification. Distinguer les tests simulés, les essais de la console Amazon et les essais sur enceintes. Indiquer ce qui reste à vérifier.
- N’utiliser que des données fictives dans les exemples et les tests. Ne jamais déposer de secrets, de journaux réels ou de sauvegardes du foyer dans Git. L’archive ZIP initiale est un instantané. Modifier les sources courantes dans `pilote/`.
