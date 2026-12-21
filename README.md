# Echo Dot, Qobuz et Devialet Phantom Ultimate

Piloter à la voix une paire de Phantom Ultimate 108 dB et une Phantom Ultimate 98 dB depuis un Echo Dot en français. Le pilote permet de demander un titre ou un artiste du catalogue Qobuz, de régler le volume et de déplacer la lecture entre deux pièces.

**État du projet • prototype à tester sur les enceintes.** Les 14 tests hors ligne passent avec un serveur simulé. La compilation chez Amazon, la reconnaissance sur Echo et le comportement des deux zones sur le réseau du foyer restent à vérifier.

[Installer le pilote](INSTALLATION.md) · [Lire l’étude de faisabilité](output/pdf/etude-echo-qobuz-phantom.pdf) · [Travailler depuis deux PC](CONTRIBUTING.md) · [Voir les changements](#journal-des-changements)

## Comment ça marche

1. **L’Echo Dot écoute.** Dites « Alexa, ouvre studio maison », puis « Joue au salon l’artiste Nina Simone ». Le [modèle français](pilote/fr-FR.json) associe la phrase à la commande `ArtisteSalon` et transmet le nom de l’artiste.
2. **Le relais vérifie la demande.** La [fonction Python sur AWS Lambda](pilote/lambda_function.py) reconnaît l’identifiant de la skill, utilise le jeton du compte Home Assistant lié et interroge le lecteur de la pièce. Elle vérifie son état, son groupe éventuel et son niveau sonore avant la lecture.
3. **Le PC du foyer gère la musique.** Home Assistant demande à Music Assistant de rechercher l’artiste et de démarrer la lecture. Pour le premier essai, activez uniquement Qobuz afin d’éviter qu’un autre catalogue soit sélectionné.
4. **Les Phantom reçoivent le son sur le réseau local.** Essayez AirPlay, puis Google Cast si vos appareils le proposent. La musique circule entre le serveur et les enceintes. L’Echo reste le microphone et donne la réponse vocale.

| Zone d’exemple | Matériel | Exemple après ouverture de la skill |
| --- | --- | --- |
| Salon | Deux 108 dB déjà associées en stéréo dans Devialet | « Passe au titre suivant au salon. » |
| Cuisine | Une 98 dB indépendante | « Baisse le son dans la cuisine. » |
| Du salon vers la cuisine | Une file en lecture et une destination libre | « Transfère la musique dans la cuisine. » |

Le modèle contient **26 commandes musicales et 172 formulations**. La pièce vient de la phrase. Un seul Echo suffit si vous êtes à portée de son microphone. Le [guide d’installation](INSTALLATION.md) donne les autres phrases et les variables à adapter.

### Que se passe-t-il quand on change de pièce ?

« Joue dans la cuisine le titre La Bohème » démarre une nouvelle recherche et remplace la file de la cuisine. « Transfère la musique dans la cuisine » déplace la file Music Assistant du salon. Le salon doit être en lecture et la cuisine libre. La reprise d’une session lancée dans l’application Qobuz n’est pas garantie.

Le pilote refuse un transfert vers une pièce occupée et un démarrage si le volume annoncé est inconnu ou excessif. Le plafond initial de **15 % par pièce** concerne le curseur du lecteur. Testez à faible niveau et calibrez chaque zone. Une confirmation vocale signale l’envoi de la commande, sans prouver que le son est effectivement sorti.

## Par où commencer ?

- **Pour essayer chez vous**, suivez d’abord [l’étape 1 du guide](INSTALLATION.md). Vérifiez la lecture, le volume, la veille et le transfert dans les deux sens avant de configurer Alexa ou d’acheter un ordinateur.
- **Pour modifier le projet**, clonez le dépôt sur chaque PC et suivez le [guide de travail avec deux sessions Codex](CONTRIBUTING.md). Chaque tâche a sa propre branche. Les deux sessions peuvent lire les mêmes [consignes du projet](AGENTS.md).
- **Pour installer la version initiale hors Git**, téléchargez [l’archive du pilote initial](output/echo-qobuz-phantom-pilote.zip). Son fichier `README.md` est le guide d’installation. L’archive reste un instantané. Le code courant se trouve dans [pilote/](pilote/).

### Tester sans compte ni enceinte

Avec Python 3.11 ou plus récent, lancez à la racine du dépôt la commande suivante. Aucun paquet supplémentaire n’est requis.

```sh
python3 -B -m unittest discover -s pilote -v
```

Sous Windows, utilisez `py -3 -B -m unittest discover -s pilote -v` si le lanceur Python est installé. Les [tests](pilote/test_pilote.py) simulent les échanges HTTPS et contrôlent notamment l’association entre les phrases et les commandes, les plafonds, les transferts et les refus d’accès.

## Plusieurs foyers et frais à prévoir

Prévoyez un serveur Home Assistant et Music Assistant par réseau local, avec les comptes et les droits Qobuz du foyer. Réutilisez le code et les procédures. Chaque installation personnelle a sa propre skill et sa propre liaison de compte. Les PC de développement peuvent être éteints si le serveur audio tourne sur une autre machine.

Aucun forfait domotique supplémentaire n’est requis. Le pilote suppose un abonnement Qobuz, une connexion Internet, un accès HTTPS sécurisé à Home Assistant et une fonction AWS Lambda. L’hébergement, AWS et l’électricité peuvent générer des frais. Publier le code sur GitHub ne déploie rien chez Amazon ou dans le foyer.

Le [connecteur Qobuz](https://music-assistant.io/music-providers/qobuz/) est non officiel. L’[intégration Devialet de Home Assistant](https://www.home-assistant.io/integrations/devialet/) cite les Phantom I et II parmi les modèles testés. Il reste à valider les Ultimate avec les lecteurs réseau de Music Assistant.

## Journal des changements

| Changement | Pourquoi et effet | Vérification |
| --- | --- | --- |
| Organisation pour deux PC | Le README explique le parcours d’une commande. Le guide de contribution et les consignes Codex expliquent comment passer d’un PC à l’autre sans perdre les changements en cours. | Reprendre la branche publiée et relancer les tests sur la seconde copie. |
| [Pilote initial](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/commit/2e86e1d84f37f648ec0da3d574975779f945b0c0) · Voix | Le modèle français distingue quatre recherches, le volume, le contrôle des pistes et le transfert dans deux pièces. | Correspondance des 26 commandes avec le relais, vérifiée hors ligne. |
| Pilote initial · Lecture et protection du volume | Le relais appelle les services Home Assistant, refuse une destination occupée et impose une limite par pièce. | Tests simulés des deux sens de transfert, des plafonds et des erreurs HTTPS. |
| Pilote initial · Installation | L’étude, le guide et l’archive autonome permettent de tester la musique avant la partie vocale. | Archive extraite et tests hors ligne. Essais matériels en attente. |

Pour chaque évolution, ajoutez en haut du tableau ce qui change, la raison, l’effet pour l’utilisateur et les tests effectués. Précisez les réglages à reprendre si nécessaire. L’[historique Git complet](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/commits/main/) conserve le détail des modifications de fichiers.
