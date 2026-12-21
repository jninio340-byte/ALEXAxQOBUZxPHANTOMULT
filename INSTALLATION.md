# Installation du pilote · Echo Dot, Qobuz et Phantom Ultimate

Ce dossier accompagne l’étude de faisabilité. Il contient un modèle français pour Alexa et un relais Python pour AWS Lambda. Le pilotage des vraies enceintes demande de configurer les comptes, le réseau et les lecteurs. Le modèle n’a pas été compilé chez Amazon. Aucun essai n’a été réalisé sur un véritable Echo, sur Qobuz ou sur les Phantom Ultimate.

**Si vous n’avez pas encore les enceintes, commencez par le simulateur ci-dessous.** Avec le matériel, passez à l’étape 1 avant de créer une skill Amazon. Conservez la paire stéréo dans Devialet.

| Nom provisoire | Destination réseau attendue | Exemple d’entité Home Assistant |
| --- | --- | --- |
| Salon | Paire stéréo de Phantom Ultimate 108 dB | `media_player.salon_ma` |
| Cuisine | Phantom Ultimate 98 dB seule | `media_player.cuisine_ma` |

Un seul Echo Dot suffit pour désigner les deux zones s’il entend la commande. Le programme ignore la pièce du microphone. Pour d’autres noms, modifier les phrases du modèle et les libellés de réponse dans le code. Garder les identifiants internes des intentions et des variables, puis reconstruire le modèle. Les noms d’entités ci-dessus sont fictifs.

## Essai sans matériel

Ce mode se suffit à lui-même. Aucun achat, compte, branchement ou accès distant n’est nécessaire. Le simulateur fonctionne avec les fichiers actuels du projet. L’ancienne archive `output/echo-qobuz-phantom-pilote.zip` contient seulement le pilote initial.

1. Extraire tous les fichiers du projet dans un même dossier. Vérifier la présence de `pilote/simulateur.py`. Installer [Python 3.11 ou plus récent](https://www.python.org/downloads/) si nécessaire. Les bibliothèques standard suffisent.
2. Sous Windows, double-cliquer sur `Lancer-simulateur.cmd` ou lancer `py -3 pilote/simulateur.py` depuis la racine du dossier. Sur macOS et Linux, utiliser `python3 pilote/simulateur.py`.
3. Laisser le terminal ouvert. Le navigateur affiche **Studio maison**. Si la page ne s’ouvre pas, copier l’adresse locale affichée dans le terminal dans le navigateur du même PC. L’adresse commence par `http://127.0.0.1:` et change à chaque démarrage.
4. Appuyer sur **Envoyer** avec la phrase préremplie, puis essayer les commandes du tableau. Pour repartir de zéro, cliquer sur **Réinitialiser**. Pour arrêter le programme, appuyer sur **Ctrl+C** dans le terminal.

| Action | Résultat simulé attendu |
| --- | --- |
| Joue au salon l’artiste Nina Simone | Le salon lit la première de trois pistes fictives. |
| Titre suivant au salon | Le salon passe à la deuxième piste. |
| Transfère la musique dans la cuisine | Le salon se tait et la cuisine reprend la deuxième piste avec son propre volume. |
| « Pause dans la cuisine », puis « Reprends dans la cuisine » | L’état passe à « En pause », puis à « En lecture ». |
| Baisse le son dans la cuisine | Le niveau passe de 7 à 5 %. |
| Bouton **Tester la limite** du simulateur | Le pilote refuse la demande à 90 % et conserve le niveau précédent. Réserver cet essai aux lecteurs fictifs. |
| « Joue au salon le titre La Bohème », puis « Transfère la musique dans la cuisine » | Le transfert est refusé. Les deux files restent indépendantes. |

Pour tester les phrases oralement depuis un PC équipé d’un microphone, on peut utiliser la dictée du système dans le champ de texte puis cliquer sur **Envoyer**. Sur Windows, utiliser **Windows + H**. Cette option peut transmettre la voix au service de dictée du système et nécessiter Internet. La saisie au clavier reste locale. La dictée ne valide pas la reconnaissance d’Alexa.

### Ce que vérifie la simulation

Le moteur compare les phrases au fichier `fr-FR.json`, construit une requête fictive et exécute le même gestionnaire Python que le relais. Les deux lecteurs en mémoire remplacent Home Assistant. La recherche d’un titre crée une seule piste. Celle d’un artiste, d’un album ou d’une playlist en crée trois. Les changements de piste se font à la demande. Les commandes acceptées suivent les formulations du modèle et les volumes de 0 à 15 peuvent s’écrire en lettres ou en chiffres.

Le serveur écoute uniquement sur cet ordinateur. Les onglets d’un même serveur partagent les mêmes deux pièces. Les données disparaissent à l’arrêt. Les réglages du vrai foyer et les mots de passe restent inutilisés. **Ne pas saisir d’identifiants.** Déployer uniquement le fichier du relais à l’étape 4. Le serveur local n’est pas destiné à être exposé sur Internet.

Pour voir un scénario automatique sans navigateur ni serveur, lancer `python3 pilote/simulateur.py --demo`. L’option `--sans-navigateur` démarre le serveur et affiche son adresse sans ouvrir de fenêtre. Remplacer `python3` par `py -3` sous Windows si nécessaire.

## 1. Vérifier la musique sans Alexa ni accès entrant

Cette étape nécessite une connexion Internet pour Qobuz.

1. Dans l’application Devialet, vérifier que les deux 108 dB forment déjà une paire. Démarrer à un niveau sonore très bas dans chaque pièce. Noter les versions du micrologiciel.
2. Sur un PC disponible, essayer [Home Assistant OS](https://www.home-assistant.io/installation/) dans une machine virtuelle avec carte réseau en **mode pont**. Éviter la mise en veille, le Wi-Fi invité, le NAT de la machine virtuelle et l’isolation des clients. Ne pas écraser le système du PC. Pour un équipement dédié, prévoir un système 64 bits récent et de préférence 4 Go de RAM ou plus. Un Raspberry Pi 4 ou plus récent peut aussi convenir. [Prérequis réseau et matériel](https://music-assistant.io/installation/).
3. Dans Home Assistant (HA), ajouter l’intégration [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) et installer l’application serveur officielle. Si le serveur est déjà installé, rattacher l’intégration HA à cette instance.
4. Dans Music Assistant (MA), activer [Qobuz](https://music-assistant.io/music-providers/qobuz/) avec l’abonnement du foyer. Utiliser uniquement Qobuz comme source musicale et une bibliothèque de test vide au départ. Le relais recherche un nom dans les sources de MA. Si vous ajoutez d’autres catalogues, une autre édition ou un autre fournisseur pourra gagner la recherche. Vérifier la provenance du résultat dans MA. Les favoris peuvent être synchronisés avec Qobuz.
5. Essayer [AirPlay](https://music-assistant.io/player-support/airplay/) pour les deux zones. En cas d’échec, essayer [Google Cast](https://music-assistant.io/player-support/google-cast/) si proposé, puis [DLNA/UPnP](https://music-assistant.io/player-support/dlna/) en dernier recours. Conserver une destination fonctionnelle par zone. Masquer les doublons créés par différents protocoles. Ne pas dissocier les deux 108 dB ni créer de groupe entre les pièces pour ce pilote.
6. Dans MA, ouvrir **Paramètres → Lecteurs** pour chaque destination. Tester le réglage de volume, fixer si disponible un maximum prudent dans les paramètres avancés et vérifier le niveau réel après veille. [Les limites MA changent l’échelle de son curseur](https://music-assistant.io/settings/individual-player/). Un pourcentage reste une consigne logicielle et ne garantit aucun niveau acoustique.
7. Dans HA, ouvrir **Outils de développement → États**. Relever les identifiants des deux lecteurs **issus de l’intégration Music Assistant**, leur état et l’attribut `volume_level`. Une enceinte peut apparaître aussi sous Devialet ou Cast. Le pilote attend les deux versions MA.
8. Dans **Outils de développement → Actions**, essayer séparément les deux blocs suivants en mode YAML après remplacement des identifiants. Contrôler le volume réel des deux zones avant chaque lancement. Commencer par visualiser le résultat de la recherche dans MA. Le premier bloc remplace la file de la zone sélectionnée. Le second peut remplacer une file résiduelle à destination.

```yaml
action: music_assistant.play_media
target:
  entity_id: media_player.salon_ma
data:
  media_id: "Nina Simone"
  media_type: artist
  enqueue: replace
```

Pendant la lecture au salon, avec la cuisine libre, tester le transfert.

```yaml
action: music_assistant.transfer_queue
target:
  entity_id: media_player.cuisine_ma
data:
  source_player: media_player.salon_ma
  auto_play: true
```

Vérifier que le salon se tait, que la cuisine reprend la bonne file et que les pistes suivantes sont présentes. Essayer le trajet inverse en inversant les deux identifiants. Une brève interruption est possible. Le transfert s’applique à une file gérée par MA. Il ne faut pas compter sur la reprise d’une session lancée dans l’application Qobuz, en Bluetooth, depuis un téléphone en AirPlay ou via l’entrée optique.

## 2. Tester le code hors ligne avant le déploiement

Le contenu du sous-dossier `pilote` se suffit à lui-même pour les tests. Utiliser Python 3.11 ou plus récent, sans paquet supplémentaire.

```sh
python3 -B -m unittest discover -s pilote -v
```

Lancer la commande depuis la racine du dossier extrait ou du dépôt. Sous Windows, remplacer `python3` par `py -3` si nécessaire. Les tests remplacent la connexion HTTPS par une simulation. Ils contrôlent le choix des actions, des destinations et les refus. Ils ne mesurent ni la reconnaissance vocale, ni le temps de démarrage, ni l’efficacité des limites sur l’enceinte.

## 3. Préparer l’accès sécurisé de ce foyer

Une skill est une extension vocale d’Alexa. La voie proposée suit la [configuration d’une skill Alexa personnalisée](https://www.home-assistant.io/integrations/alexa.intent/) pour le compte développeur, la région, le déclencheur et la liaison du compte. Le relais fourni appelle ensuite l’[API REST de HA](https://developers.home-assistant.io/docs/api/rest/) directement. Il remplace l’exemple de relais de cette page. Il ne demande ni bloc `intent_script`, ni intégration de lecture sur les Echo, ni clé Qobuz dans Lambda.

- Réserver cette installation à un **seul foyer**. Créer un utilisateur Home Assistant dédié non administrateur, distinct des administrateurs, et protéger les comptes. Un utilisateur standard peut encore agir sur d’autres entités HA. Privilégier une instance dédiée à l’audio si le logement contient des appareils sensibles.
- Prévoir un nom DNS public stable et un accès HTTPS sur le port 443 avec certificat valide et renouvelé. Par exemple, un nom dynamique et un serveur mandataire inverse correctement sécurisé. Respecter les [réglages HTTP de HA](https://www.home-assistant.io/integrations/http/) pour les mandataires de confiance. Restreindre les routes au nécessaire quand c’est possible, avec les pages et ressources requises pour la connexion OAuth. Ne pas publier les ports bruts 8123 ou 8095, les flux audio, les interfaces Devialet ou les jetons. Ne jamais ignorer une erreur de certificat.
- Depuis un réseau mobile extérieur, vérifier que la page de connexion HTTPS du bon foyer s’affiche et que l’API sans authentification refuse l’accès. Un réseau derrière une adresse partagée de l’opérateur (CGNAT) peut nécessiter un accès entrant adapté ou un relais sécurisé existant. Si cet accès n’est pas disponible, conserver le test local. L’option vocale par Lambda en dépend.
- Prévoir les coûts éventuels de DNS, d’hébergement, d’électricité et d’AWS. Vérifier les [conditions de facturation Lambda](https://aws.amazon.com/lambda/pricing/) et configurer des alertes. Aucun abonnement Home Assistant Cloud, Roon ou service d’IA n’est requis par ce code.

## 4. Créer la skill personnelle en français

1. Ouvrir la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask) avec le **compte Amazon des Echo du foyer**. Créer une skill **Custom**, langue **French (FR)**, hébergement **Provision your own**. Relever le Skill ID. Vérifier que l’Echo utilise le français de France.
2. Dans **Interaction Model → JSON Editor**, coller `pilote/fr-FR.json`. Enregistrer et compiler. Le nom d’invocation proposé est « studio maison ». Si la console en refuse le nom, le modifier et adapter les phrases d’essai. Garder les autres identifiants exactement tels quels.
3. Dans AWS, créer une fonction Lambda Python récente en région **Europe (Irlande)**, avec le rôle d’exécution minimal. Remplacer le fichier `lambda_function.py` par celui du dossier `pilote`. Conserver le gestionnaire `lambda_function.lambda_handler`. Régler le délai à environ 7 secondes. Ajouter **uniquement** le déclencheur Alexa Skills Kit limité à ce Skill ID. Laisser désactivée toute URL publique de fonction. Ne pas enregistrer les événements complets dans les journaux.
4. Renseigner les variables d’environnement ci-dessous et déployer la fonction. Dans **Endpoint** de la skill, sélectionner AWS Lambda et renseigner l’ARN de cette fonction pour la région par défaut et l’Europe si nécessaire.

| Variable | Exemple à adapter |
| --- | --- |
| `SKILL_ID` | `amzn1.ask.skill.EXEMPLE` |
| `HA_URL` | `https://audio.example.org` sans chemin |
| `LECTEUR_SALON` | `media_player.salon_ma` |
| `LECTEUR_CUISINE` | `media_player.cuisine_ma` |
| `PLAFOND_SALON` | `15` par défaut, à calibrer indépendamment |
| `PLAFOND_CUISINE` | `15` par défaut, à calibrer indépendamment |

5. Dans **Account Linking**, utiliser le flux OAuth 2 **Authorization Code Grant** avec identifiants transmis dans le corps de la requête. Pour l’Europe, selon la documentation HA, utiliser les valeurs ci-dessous. Contrôler la région et les URI de redirection affichées dans la console. L’authentification associe la skill au serveur local via un jeton temporaire. Le code n’a besoin d’aucun jeton permanent.

| Champ | Valeur |
| --- | --- |
| Authorization URI | `https://audio.example.org/auth/authorize` |
| Access Token URI | `https://audio.example.org/auth/token` |
| Client ID européen | `https://layla.amazon.com/` avec la barre finale |
| Client Secret | Valeur aléatoire dédiée si obligatoire. Home Assistant indique ne pas la vérifier. |
| Scope | `intent` selon le guide HA. Cette valeur ne restreint pas les permissions du compte HA aux enceintes. |

6. Activer les essais en mode **Development**. Dans l’application Alexa du bon compte, ouvrir les skills en développement, activer la skill et la lier au compte HA dédié. Commencer dans le simulateur avec « ouvre studio maison ». Une commande de lecture simulée peut déclencher une vraie enceinte une fois les comptes liés. Tester ensuite sur l’Echo à volume réduit.

## 5. Phrases à essayer

Commencer par « Alexa, ouvre studio maison », puis prononcer la phrase après l’invite. Pour une commande en une fois, essayer « Alexa, demande à studio maison de jouer au salon le titre La Bohème ». La reconnaissance de l’invocation et des noms propres dépend d’Alexa.

| Phrase après ouverture | Résultat visé |
| --- | --- |
| Joue au salon l’artiste Nina Simone | File de titres de l’artiste, si disponible |
| Joue dans la cuisine l’album Kind of Blue | Recherche d’un album |
| Lance au salon ma playlist Jazz du matin | Recherche de playlist, selon le compte |
| Règle le volume du salon à cinq pour cent | Valeur sur le curseur du lecteur MA |
| Baisse le son dans la cuisine | Moins deux points dans la limite prévue |
| Mets la musique en pause au salon | Pause sur la paire |
| Reprends la lecture au salon | Reprise si le lecteur est en pause |
| Passe au titre suivant au salon | Piste suivante si la file en contient une |
| Transfère la musique dans la cuisine | Déplace la file du salon vers la 98 dB |
| Arrête la musique dans la cuisine | Arrêt du lecteur, sans extinction matérielle |

Après chaque commande la session se ferme. « Alexa, stop » seul peut agir sur l’Echo. Le pilote demande la pièce et le type de contenu avant le nom recherché pour limiter les ambiguïtés. Les titres uniquement numériques et certains signes sont écartés pour éviter leur interprétation comme identifiant local ou chemin de fichier. En cas d’homonyme, le résultat choisi par MA peut différer. Tester le titre dans MA avant de modifier le modèle Alexa.

## 6. Vérifier avant de dupliquer

- Le relais vérifie le Skill ID, le jeton du compte, les deux identifiants statiques et le volume annoncé. Une demande de volume absolu au-dessus du plafond est refusée. Les démarrages sont bloqués si le volume est inconnu ou excessif. Un lecteur arrêté qui n’annonce aucun volume peut nécessiter un premier lancement manuel à bas niveau.
- Le transfert exige une source en lecture et une destination libre. Une zone indiquée comme groupée avec une autre est refusée. Les commandes manuelles externes et les changements simultanés peuvent échapper à ces vérifications. Le plafond de la skill ne constitue pas un limiteur matériel.
- La confirmation orale indique que la demande a été envoyée. Si Alexa signale un délai dépassé, vérifier le lecteur avant de répéter la commande.
- Essayer deux titres absents des favoris, deux artistes, deux albums, puis la pause, la reprise, le titre suivant et les deux transferts. Vérifier le refus de volume **uniquement dans les tests simulés**. Répéter les essais de lecture après mise en veille et redémarrage du PC. Ne pas expérimenter un niveau dangereux sur une vraie enceinte.
- Pour chaque autre foyer, réutiliser seulement les fichiers et les étapes. Utiliser le compte Amazon, les droits Qobuz, le serveur, le nom HTTPS, les entités, l’application et les autorisations propres au foyer. Vérifier qu’une commande de A n’a aucun effet chez B. Pour retirer le pilote, désactiver la skill, révoquer la liaison dans HA, supprimer le déclencheur et fermer l’accès distant devenu inutile.
- Pour une diffusion à d’autres utilisateurs sans compte développeur, étudier la certification, les règles musicales d’Amazon, les droits Qobuz et la séparation des comptes. Le mode de développement personnel ne fournit pas un service commercial distribué.

## Sources communautaires

[Music Assistant Alexa Voice](https://github.com/Shaffer-Softworks/music-assistant-alexa-voice) est une piste pour piloter des lecteurs MA. Son modèle fourni est en anglais. [Alexa HA Assist Bridge](https://github.com/foXaCe/alexa-ha-assist-bridge/blob/main/skill-package/interactionModels/custom/fr-FR.json) donne un exemple français de saisie libre. Le pilote ici utilise ses propres intentions et son propre relais. La documentation du [lecteur Alexa dans MA](https://music-assistant.io/player-support/alexa/) concerne la lecture sur les Echo.

Le [fournisseur Qobuz de MA](https://github.com/music-assistant/server/blob/2.11.0/music_assistant/providers/qobuz/__init__.py) est signalé [non officiel](https://github.com/music-assistant/server/blob/2.11.0/music_assistant/strings.json). L’[intégration HA Devialet](https://www.home-assistant.io/integrations/devialet/) ne liste que Phantom I et II parmi les modèles testés. Aucun fonctionnement de bout en bout n’est certifié pour les Ultimate dans les sources étudiées.
