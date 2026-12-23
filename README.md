# Echo Dot, Qobuz et Devialet Phantom Ultimate

## Studio Maison pour Windows

**[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/latest/download/StudioMaison.exe)** · [Première installation dans un foyer](BUREAU.md) · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/latest/download/StudioMaison.exe.sha256)

**Studio Maison 1.5** réunit l’installation du foyer, les commandes Alexa et la lecture Qobuz sur Windows 10 ou 11 x64. Ajoutez vos propres pièces, puis choisissez où écouter votre musique.

[Première installation](BUREAU.md#première-installation) · [Passer à la 1.5](BUREAU.md#mise-à-jour) · [Tester le foyer](BUREAU.md#vérifications-finales)

**Dites « Alexa, Studio Maison »**, puis votre commande. Activez **Enchaîner les commandes** pour continuer tant qu’Alexa écoute. Dans [Conversation](BUREAU.md#conversation), vous pouvez choisir la pause ou une baisse progressive du volume à l’ouverture de la skill. Les réglages de reprise restent propres au foyer.

**Pour un nouveau foyer**, autorisez le compte Amazon développeur puis choisissez [Installer la skill](BUREAU.md#4-alexa). Studio Maison recherche un brouillon compatible avant d’en créer un. Si Amazon refuse la création, le parcours manuel reste disponible.

**Pour une installation existante**, arrêtez le relais avant la mise à jour et relancez-le depuis la 1.5. Les modèles 1.3 et 1.4 restent compatibles. Vérifiez la liaison dans **Gestion Alexa**. Si vous ajoutez des pièces ou des raccourcis, synchronisez la sélection avec le relais arrêté, puis utilisez **Tester les phrases**.

**Pour une action fixe sans répéter « Studio Maison »**, choisissez [Alexa Smart Home](BUREAU.md#alexa-smart-home) ou l’[assistant des routines personnelles](BUREAU.md#routines-personnelles). La première méthode crée des scripts que vous exposez à Alexa. La seconde prépare des phrases à valider dans l’application Alexa. Les recherches libres de titres passent toujours par la skill.

![Création et mise à jour des scripts d’un foyer de démonstration](docs/smart-home.png)

| Dans l’application | Ce que vous pouvez faire |
| --- | --- |
| [Gestion Alexa](BUREAU.md#gestion-alexa) | Vérifier les autorisations, réparer la skill de développement ou la désactiver sans effacer le brouillon. |
| [Alexa Smart Home](BUREAU.md#alexa-smart-home) | Relier Home Assistant, choisir les scripts à créer, vérifier les doublons et préparer leur exposition à Alexa. La liaison Nabu Casa peut nécessiter un abonnement. |
| [Routines personnelles](BUREAU.md#routines-personnelles) | Préparer le déclencheur et l’action à recopier dans Alexa, puis suivre les routines que vous avez confirmées. |
| [Conversation](BUREAU.md#conversation) | Enchaîner les demandes, sélectionner les pièces à interrompre et régler le retour automatique de 0 à 10 secondes après la fin de session. |
| [Associer un Echo](BUREAU.md#associer-un-echo) | Définir la pièce d’un appareil pour les commandes sans lieu explicite. |
| [Raccourcis](BUREAU.md#raccourcis) | Associer une phrase courte à une commande et copier la formule à utiliser dans une routine personnelle Alexa. |
| [Écoute locale](BUREAU.md#écoute-locale) | Détecter le mot « Alexa » au micro du PC, y compris pour d’autres demandes. L’activation est manuelle pour chaque session. Le PC ne reçoit pas de signal général de réveil de l’Echo. |
| [Pièces](BUREAU.md#enceintes-du-foyer) | Retrouver automatiquement les lecteurs compatibles de Music Assistant. Créer, renommer ou retirer des pièces sans nombre prédéfini. Le compteur « +1 » indique un lecteur réseau disponible à affecter. |
| [Importer de Home Assistant](BUREAU.md#importer-les-pièces-de-home-assistant) | Reprendre les noms du foyer sans jeton, ou par accès ponctuel au serveur local. Vous choisissez les noms à importer et le lecteur de chaque pièce. |
| [Plafonds de volume](BUREAU.md#réglages-disponibles) | Choisir le plafond par pièce dans **Pièces**. La valeur initiale est de 5 %. Plage de 1 à 5 % pour le PC et de 1 à 15 % pour le réseau. |
| [Commandes Alexa](BUREAU.md#commandes-alexa) | Synchroniser les noms choisis avec la skill de développement et consulter les phrases correspondantes. Jusqu’à 20 pièces vocales dans ce modèle. |
| [Tester les phrases](BUREAU.md#tester-la-reconnaissance) | Vérifier les exemples chez Amazon, consulter les erreurs d’action, de pièce ou de paramètre et voir les formulations du foyer. |
| [Options de lecture](BUREAU.md#commandes-de-lecture) | Régler la sourdine, l’ordre et la répétition, identifier un titre, ajouter aux favoris ou à la file, programmer un arrêt ou transférer la lecture. |
| [Lecteur Qobuz](BUREAU.md#diffusion-dans-plusieurs-pièces) | Écouter dans une ou plusieurs pièces. Choisissez des files indépendantes ou une file commune pour un groupe permanent compatible dans Music Assistant. |
| [Tunnel Alexa](BUREAU.md#tunnel-alexa) | Conserver le tunnel temporaire ou utiliser une adresse fixe avec un domaine et un jeton Cloudflare. |

**État des essais** — Sur une installation existante, les six contrôles du diagnostic Amazon ont réussi. Un script de pause a été créé et exécuté dans Home Assistant. Le relais a reçu la commande et Music Assistant l’a acceptée, lecteur au repos. La création d’une skill sur un compte vierge, la réparation et le retrait ont été testés en simulation. La découverte des scripts sur Echo, les routines du téléphone et les essais sur Phantom Ultimate restent à vérifier sur place.

[Voir le tableau de bord](docs/bureau.png) · [Guide technique](INSTALLATION.md) · [Lire l’étude de faisabilité](output/pdf/etude-echo-qobuz-phantom.pdf) · [Travailler depuis deux PC](CONTRIBUTING.md) · [Voir les changements](#journal-des-changements)

## Écouter Qobuz depuis la console Alexa

Après avoir enregistré les pièces, ouvrez **Commandes Alexa** et synchronisez la sélection avec le relais arrêté. Relancez le relais. Dans la [console Amazon](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Saisissez « ouvre studio maison », puis une phrase proposée par l’application, comme « joue au bureau le titre get lucky » pour une pièce nommée Bureau.

Vous pouvez nommer une pièce, utiliser la pièce de l’Echo associé, réutiliser la dernière pièce commandée ou dire « joue partout le titre Get Lucky » pour les pièces synchronisées. « Coupe le son au salon » active la sourdine. « Stop au salon » arrête la musique. « Stop » seul ferme le dialogue. Pour transférer une file Qobuz, nommez les deux pièces. La file de départ remplace celle de destination. Consultez le [guide des commandes et des limites](BUREAU.md#commandes-de-lecture).

Le mode automatique démarre à l’ouverture de la session Windows du foyer et fonctionne sans limite de deux heures. Un [tunnel nommé](BUREAU.md#tunnel-alexa) évite le changement de destination Amazon après une coupure. Sans domaine, l’application renouvelle le tunnel temporaire et attend la confirmation du simulateur. [Guide du relais et des commandes](ALEXA-PC.md)

## Préparer un profil dans le navigateur

Cet outil facultatif du dépôt sert à préparer un profil et des variables pour le pilote à deux zones. Son formulaire à cinq étapes est distinct de l’[assistant Windows à six étapes](BUREAU.md). Le choix « Sur les Phantom » demande les identifiants des deux lecteurs. L’export seul ne les associe pas à la version Windows.

Sous Windows, ouvrez [Configurer-foyer.cmd](Configurer-foyer.cmd) dans votre copie du projet. Sur les autres systèmes, ouvrez [pilote/foyer.html](pilote/foyer.html) depuis le dossier local ou lancez `python3 -B pilote/simulateur.py --foyer`. L’assistant fonctionne sans compte et garde vos réglages en mémoire jusqu’à l’export.

1. Choisissez **Sur ce PC** pour commencer sans enceinte. Suivez les liens de l’étape **Musique** pour connecter Qobuz dans Music Assistant et activer le lecteur du navigateur.
2. Pour tester la compréhension du français, utilisez le [kit Alexa](ALEXA.md). Le profileur peut tester les phrases écrites avant la liaison avec le foyer.
3. Enregistrez le profil hors du dépôt. Lorsque vous aurez le matériel, rouvrez-le, choisissez **Sur les Phantom** et suivez le [protocole d’écoute dans les deux pièces](DEVIALET.md). Les réglages du profil ne changent aucune enceinte à distance.

## Reprendre le développement sur un autre PC

La branche commune `main` contient le pilote Alexa, le simulateur et le lanceur Windows. [Ouvrez une copie Git dans Codex](CONTRIBUTING.md#préparer-chaque-pc-une-seule-fois) pour recevoir les mises à jour. Si une tâche est encore sur une autre branche, reprenez celle indiquée par le premier PC. Le [guide de passage entre les deux PC](CONTRIBUTING.md#demandes-prêtes-à-utiliser-dans-codex) donne les messages à copier dans Codex.

Le [profileur Alexa](ALEXA.md) permet de vérifier de nouvelles phrases sans lancer de musique. Dans l’onglet **Test**, les commandes du [relais PC](ALEXA-PC.md) ont un effet réel. La machine virtuelle, les comptes et les réglages audio restent sur le PC où ils ont été configurés.

## Installer le serveur depuis les sources Windows

Si vous utilisez l’EXE, passez directement par [Installation → Serveur](BUREAU.md#2-serveur). Les commandes suivantes concernent la copie du dépôt.

Depuis votre copie Git, double-cliquez sur [Installer-Studio.cmd](Installer-Studio.cmd). Si vous souhaitez uniquement essayer le lanceur, téléchargez [le ZIP de la branche principale](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/archive/refs/heads/main.zip) et choisissez **Extraire tout** avant de l’ouvrir. Le [lanceur Windows](windows/Studio-Maison.ps1) prépare VirtualBox et Home Assistant OS. Une fois le compte local créé dans le navigateur, revenez au lanceur et appuyez sur **Entrée** pour ouvrir l’assistant officiel de Music Assistant. Choisissez Qobuz, puis le lecteur Web **Cet appareil**. Votre PC peut servir de lecteur avant l’arrivée des Phantom.

[Instructions courtes](LIRE-AVANT.txt) · [Détails et dépannage](INSTALLATION.md#installation-assistée-sur-windows)

Le lancement requiert un PC Windows x64 compatible, Internet pour les téléchargements et le streaming, ainsi qu’un abonnement Qobuz actif. Les autorisations Windows, la création du compte local et la connexion à Qobuz se font sur le PC. Si le serveur existe déjà, ouvrez-le directement et réutilisez-le.

## Essayer sans matériel

Sur un PC équipé de [Python 3.11 ou plus récent](https://www.python.org/downloads/), ouvrez le dossier du projet. Sous Windows, double-cliquez sur **Lancer-simulateur.cmd** après avoir extrait le ZIP. Vous pouvez aussi lancer le programme dans un terminal.

```sh
python3 pilote/simulateur.py
```

Sous Windows, utilisez `py -3 pilote/simulateur.py` si nécessaire. Le navigateur affiche deux lecteurs fictifs. Essayez **Envoyer**, **Titre suivant**, **Vers la cuisine**, puis **Tester la limite**. Vous devez voir la deuxième piste passer du salon à la cuisine et une demande de volume à 90 % être refusée. Pour arrêter le programme, appuyez sur **Ctrl+C** dans le terminal.

Le simulateur exécute la fonction de commande du projet sur votre ordinateur. Il ne consulte aucun catalogue et ne produit aucun son. La reconnaissance des phrases écrites s’appuie sur les exemples du modèle français. Les essais de la voix, du catalogue et des enceintes sont à faire séparément. [Détails et autres scénarios](INSTALLATION.md#essai-sans-matériel).

## Comment ça marche

Dans **l’EXE Windows**, l’application et le relais Alexa ne commandent que les lecteurs associés au foyer. Music Assistant transmet la musique à l’enceinte sélectionnée ou au lecteur autonome Sendspin du PC. Avant la lecture, le relais vérifie l’identité, la source et le niveau du lecteur. L’[installation Windows](BUREAU.md) ne demande ni déploiement Lambda ni ouverture de Home Assistant sur Internet.

### Variante avec AWS Lambda, Echo et Phantom

Le parcours ci-dessous décrit le fonctionnement visé par le pilote AWS Lambda. La découverte d’une enceinte dans Music Assistant ne suffit pas à lui affecter une pièce dans ce pilote.

1. **L’Echo Dot écoute.** Dites « Alexa, ouvre studio maison », puis « Joue au salon l’artiste Nina Simone ». Le [modèle français](pilote/fr-FR.json) associe la phrase à la commande `ArtisteSalon` et transmet le nom de l’artiste.
2. **Le relais vérifie la demande.** La [fonction Python sur AWS Lambda](pilote/lambda_function.py) reconnaît l’identifiant de la skill, utilise le jeton du compte Home Assistant lié et interroge le lecteur de la pièce. Elle vérifie son état, son groupe éventuel et son niveau sonore avant la lecture.
3. **Le PC du foyer gère la musique.** Home Assistant demande à Music Assistant de rechercher l’artiste et de démarrer la lecture. Pour le premier essai, activez uniquement Qobuz afin d’éviter qu’un autre catalogue soit sélectionné.
4. **Les Phantom reçoivent le son sur le réseau local.** Essayez AirPlay, puis Google Cast si vos appareils le proposent. La musique circule entre le serveur et les enceintes. L’Echo reste le microphone et donne la réponse vocale.

| Zone d’exemple | Matériel | Exemple après ouverture de la skill |
| --- | --- | --- |
| Salon | Deux 108 dB déjà associées en stéréo dans Devialet | « Passe au titre suivant au salon. » |
| Cuisine | Une 98 dB indépendante | « Baisse le son dans la cuisine. » |
| Du salon vers la cuisine | Une file en lecture et une destination libre | « Transfère la musique dans la cuisine. » |

Le modèle contient **26 commandes musicales et 182 formulations** pour les deux pièces. La pièce vient de la phrase. Le [guide technique](INSTALLATION.md) donne les autres phrases et les variables à adapter. Les deux zones ont été testées en simulation.

### Transfert de la file avec le pilote Lambda

« Joue dans la cuisine le titre La Bohème » démarre une nouvelle recherche et remplace la file de la cuisine. « Transfère la musique dans la cuisine » déplace la file Music Assistant du salon. Le salon doit être en lecture et la cuisine libre. La reprise d’une session lancée dans l’application Qobuz n’est pas garantie.

Le pilote à deux zones refuse un transfert vers une pièce occupée et un démarrage si le volume annoncé est inconnu ou excessif. Lambda utilise **15 % par pièce** en l’absence de réglage explicite. L’assistant Web propose initialement **5 % par pièce**. Ces valeurs concernent le curseur du lecteur. Testez à faible niveau et calibrez chaque zone. Une confirmation vocale signale l’envoi de la commande, sans prouver que le son est effectivement sorti.

## Par où commencer ?

- **Une fois les enceintes disponibles**, suivez d’abord [l’étape 1 du guide](INSTALLATION.md). Vérifiez la lecture, le volume, la veille et le transfert dans les deux sens avant de configurer Alexa ou d’acheter un ordinateur.
- **Pour modifier le projet**, clonez le dépôt sur chaque PC et suivez le [guide de travail avec deux sessions Codex](CONTRIBUTING.md). Chaque tâche a sa propre branche. Les deux sessions peuvent lire les mêmes [consignes du projet](AGENTS.md).
- **Pour consulter le pilote initial hors Git**, téléchargez [l’archive du pilote initial](output/echo-qobuz-phantom-pilote.zip). Son fichier `README.md` est le guide d’installation. Cette archive historique ne contient pas le simulateur. Pour obtenir tous les fichiers actuels, utilisez **Code → Download ZIP** sur la branche souhaitée. Le code courant se trouve dans [pilote/](pilote/).

### Tester sans compte ni enceinte

Avec Python 3.11 ou plus récent, lancez à la racine du dépôt la commande suivante. Aucun paquet supplémentaire n’est requis.

```sh
python3 -B -m unittest discover -s pilote -v
```

Sous Windows, utilisez `py -3 -B -m unittest discover -s pilote -v` si le lanceur Python est installé. Les [tests](pilote/test_pilote.py) simulent les échanges HTTPS et contrôlent notamment l’association entre les phrases et les commandes, les plafonds, les transferts et les refus d’accès.

## Plusieurs foyers et frais à prévoir

Prévoyez une installation, des comptes et une skill propres à chaque foyer. Seul l’EXE est à copier. En mode PC, le lecteur et le relais ont besoin du PC allumé et de la session Windows ouverte. Un deuxième PC utilisé uniquement pour développer peut être éteint.

L’EXE utilise un abonnement Qobuz, Internet et un tunnel Cloudflare. L’option d’adresse fixe requiert un domaine. Le pilote Lambda ajoute un accès HTTPS sécurisé à Home Assistant et une fonction AWS Lambda. L’hébergement, AWS et l’électricité peuvent générer des frais. Publier le code sur GitHub ne déploie rien chez Amazon ou dans le foyer.

Le [connecteur Qobuz](https://music-assistant.io/music-providers/qobuz/) est non officiel. L’[intégration Devialet de Home Assistant](https://www.home-assistant.io/integrations/devialet/) cite les Phantom I et II parmi les modèles testés. Il reste à valider les Ultimate avec les lecteurs réseau de Music Assistant.

## Journal des changements

| Changement | Pourquoi et effet | Vérification |
| --- | --- | --- |
| Choix de pièce en deux temps | Le nom de la pièce pouvait être interprété comme un arrêt. Le modèle Windows lui réserve une intention et demande le morceau. La pièce est consommée à la prochaine réponse de la même session, sans imposer de pièce par défaut. | Tests simulés de sélection, correction, annulation, commande unique, expiration et séparation des Echo. Le test vocal vérifie aussi les pièces prononcées seules. |
| Délai de lancement Qobuz depuis Alexa | Une demande libre réutilise sa recherche pendant la commande. Pour un lecteur individuel, le relais peut annoncer l’envoi puis attendre plus longtemps la confirmation de Music Assistant sans rejouer le morceau. Une expiration ou une réponse illisible ne déclenche plus le conseil de vérifier la VM. | Simulations de recherche, de lecture lente, de panne avant envoi, de doublon et de fin de dialogue. Contrôles distincts du transport Python et du relais Node. |
| Transfert vers une pièce dont la file contient encore des titres | Studio Maison utilise un seul transfert Music Assistant pour remplacer la file au repos ou en pause. Le profil peut aussi autoriser le remplacement d’une lecture en cours. Les lecteurs et les repères des deux files sont revérifiés avant l’envoi. | Tests simulés de remplacement, aller-retour, changement concurrent, refus de groupe et absence de répétition en cas d’erreur. |
| Plafond individuel jusqu’à 100 % | Le profil peut autoriser les lecteurs choisis, y compris le PC appairé. Les commandes vocales et les boutons suivent le plafond de chaque pièce. Un changement de plafond laisse intact le volume de lecture. | Tests simulés à 100 %, refus à 101 %, limites individuelles en file commune et réappairage du PC. Vérification des réglages réels sans envoi de volume. |
| Choix locaux de volume et de pièce | Le profil peut autoriser une seule enceinte réseau identifiée à atteindre 20 %. Le plafond initial reste à 5 %. L’option de pièce explicite demande le lieu quand il manque dans une commande vocale. | Tests simulés des limites par lecteur, des identités et des demandes avec ou sans nom de pièce. |
| Attente du DNS des tunnels temporaires | Quand le nom temporaire Cloudflare reste introuvable, le relais conserve la même adresse jusqu’à 150 essais espacés de deux secondes. Une nouvelle adresse demanderait une nouvelle propagation. Les autres échecs gardent la limite de 45 essais. | Simulation de résolution tardive suivie du rejet attendu, des délais bornés et de l’arrêt manuel. |
| Correctif local de la sortie Sendspin avec Music Assistant 2.11 | Pendant la lecture ou la pause, le protocole actif peut être l’identifiant du client. Le pilote reconnaît cette forme uniquement pour la sortie Sendspin unique et disponible du PC appairé, avec contrôle du volume local. Cela permet notamment de demander une pause pendant la lecture. | Huit tests simulés supplémentaires couvrent les cas compatibles et les refus, dont les groupes, les lecteurs Web et les sorties ambiguës. Le cas a été observé sur un lecteur Windows réel. |
| Studio Maison 1.5 pour Windows | [Installer la skill](BUREAU.md#4-alexa) automatise la recherche et la création du brouillon français. Gestion Alexa vérifie les accès et propose la réparation ou la désactivation. [Alexa Smart Home](BUREAU.md#alexa-smart-home) synchronise les scripts sélectionnés et le relais écoute leurs événements. L’assistant de routines accompagne la validation sur téléphone. | Diagnostic Amazon et commande de pause via Home Assistant réels. Compensation du décalage d’horloge de la VM sans élargir la fenêtre d’acceptation. Création de skill et retraits simulés. Tests Python, Node, PowerShell et WPF, comparaison des sources du bundle et mise à jour depuis la 1.4 en dossier isolé. |
| Studio Maison 1.4 pour Windows | Pour éviter de répéter le nom de la skill, la [conversation](BUREAU.md#conversation) permet plusieurs commandes rapprochées et des raccourcis personnalisés. Les Echo peuvent être associés à une pièce. La musique peut se suspendre ou baisser progressivement et reprendre si la même piste est encore vérifiée. Le micro local facultatif couvre les demandes hors skill pendant une durée choisie. | Compilation de développement et profilage chez Amazon, enchaînement dans le simulateur et pause puis reprise du lecteur PC vérifiés. Tests Python, Node, PowerShell et WPF, comparaison des sources du bundle et migration depuis la 1.3 en dossier isolé. Détection locale sur voix synthétiques, association et atténuation sur données fictives. |
| Studio Maison 1.3 pour Windows | Le [modèle vocal](BUREAU.md#commandes-alexa) distingue notamment arrêt, reprise et sourdine, gère les noms en fin de phrase et retient la dernière pièce. Les options de lecture, les minuteries, le transfert et la diffusion collective utilisent les lecteurs et plafonds du foyer. Le test de reconnaissance permet de contrôler le modèle avant l’écoute. | Compilation de développement Amazon, profilage écrit des 18 cas ciblés et des 83 exemples historiques du salon, vérification de la sourdine et du retour au niveau initial via le simulateur. Tests Python, Node, PowerShell et WPF, comparaison des sources du bundle et migration isolée depuis la 1.2. Les modes à plusieurs pièces et les échéances de minuterie sont simulés. |
| Studio Maison 1.2 pour Windows | Pour adapter l’installation à chaque logement, [Pièces](BUREAU.md#enceintes-du-foyer) détecte les lecteurs et accepte les noms importés de Home Assistant, avec un plafond par pièce. Le modèle Alexa reprend les pièces choisies. Le lecteur diffuse sur plusieurs files ou une [file commune](BUREAU.md#diffusion-dans-plusieurs-pièces) après contrôle des membres. | Tests Python, Node, PowerShell et WPF, comparaison des sources du bundle et mise à jour isolée depuis la 1.1. Contrôle du catalogue, du lecteur et du brouillon existant sans modifier le foyer. Import Home Assistant, compilation Alexa personnalisée, reprise sur échec et diffusion multiple simulés. |
| Studio Maison 1.1 pour Windows | La nouvelle [page Pièces](BUREAU.md#enceintes-du-foyer) permet de choisir les lecteurs de Music Assistant et les plafonds du salon et de la cuisine. L’association ne demande plus de lecteur Web. L’[adresse fixe](BUREAU.md#tunnel-alexa) évite de changer le point d’entrée après une coupure. Le test automatique repère les réglages manquants avant la première écoute. | Tests Python, Node, PowerShell, interface WPF, installation isolée et vérification de l’EXE. Inventaire, lecteur et catalogue du foyer consultés sans écriture. Ouverture confirmée via le simulateur Amazon sur le relais temporaire existant. Enceintes réseau et tunnel nommé simulés. |
| Guide d’installation Windows 1.0 | Le [guide illustré](BUREAU.md) distingue les sorties du PC des enceintes réseau. Il précise les validations manuelles, le périmètre des réglages et les essais à effectuer dans chaque foyer. | Parcours relu dans l’EXE et ses sources, déploiement isolé et consultation du lecteur et du catalogue sur une installation existante. Aucun changement de programme ni essai sur Phantom. |
| Application Windows 1.0 | Un seul EXE installe l’interface et ses outils par utilisateur. Un nouvel assistant guide le premier démarrage. La recherche Qobuz, les commandes de lecture, la sortie et les réglages sont accessibles depuis le bureau. | Déploiement sur un profil de test isolé, essai de l’interface avec données fictives, détection du lecteur et recherche Qobuz en lecture seule sur le foyer existant. Les opérations d’installation du serveur et d’écriture sur les comptes sont testées en simulation pour cette version. |
| Démarrage automatique et lecteur autonome | À l’ouverture de session Windows, le relais reprend la VM du kit, retrouve Music Assistant et lance Sendspin sur la sortie associée. En cas de panne, il recrée le tunnel, met à jour la skill de développement et contrôle la réponse du simulateur. | Écoute Qobuz confirmée sur les haut-parleurs avec le lecteur Web au repos. Perte réelle du tunnel, poursuite de la lecture et retour des commandes Alexa vérifiés. Tâche déclenchée depuis le Planificateur et reprise de VM enregistrée vérifiées. Durée de 2 h 30 et rotation future des accès testées en simulation. |
| Console Alexa vers Qobuz sur PC | Le [relais de développement](ALEXA-PC.md) associe le compte du simulateur à un seul lecteur Web et une seule source Qobuz. Le plafond de commande est fixé à 5 %. Les lanceurs ouvrent puis ferment le tunnel et rétablissent le service d’origine. | Écoute confirmée sur le PC, commandes de titre, d’album, de pause, de reprise et de piste suivante vérifiées dans la console. Transfert refusé. Arrêt, restauration et relance vérifiés. « Stop » seul ferme maintenant le dialogue avec le relais PC. |
| Reprise et transfert en français | Le premier modèle confondait deux demandes et en écartait deux autres. Dix exemples supplémentaires couvrent les deux pièces. L’intention intégrée de retour à l’accueil clôt la session sans commande musicale. | [Essais dans la console Amazon](ALEXA.md#résultats-du-21-décembre-2026) — 182 formulations conformes, 10 demandes de contrôle conformes après correction et 36 tests Python locaux réussis. Dans le simulateur Amazon, « stop » seul a produit une erreur de communication à deux reprises. |
| Qobuz sur le PC | Le guide précise comment isoler le lecteur du navigateur et contrôler le format audio. | Lecture Qobuz entendue sur les haut-parleurs Windows, pause, reprise et titre suivant vérifiés. Sur le premier titre, Music Assistant indiquait du FLAC stéréo 24 bits à 88,2 kHz en entrée et 16 bits à 44,1 kHz vers le lecteur. Ces formats sont propres à cet essai. |
| Assistant de configuration et essais physiques | Cinq étapes permettent de préparer le lecteur PC ou les deux zones, d’enregistrer un profil par foyer et d’exporter les variables Lambda. Le [guide Devialet](DEVIALET.md) décrit les mesures à relever sur place. | Parcours PC et Phantom, refus de doublons et de plafonds excessifs, export et réouverture vérifiés dans le navigateur. Aucun test matériel sur les Phantom. |
| Tests français pour Alexa | Le [kit de test](ALEXA.md) produit le modèle, la fonction Lambda et un relevé de 172 phrases. Le mode en ligne permet d’interroger le profileur de développement pour 26 ou 172 phrases. | 35 tests Python locaux au total, dont des réponses Amazon simulées. La compilation, les résultats du profileur Amazon et le microphone restent à vérifier séparément. |
| Installation sur Windows | Le lanceur signale un service VirtualBox désactivé avant la création de la VM. Le guide explique comment reprendre une installation existante. | Diagnostic Windows et deux suites PowerShell réussis. Démarrage réel de Home Assistant OS 18.4 et de Music Assistant 2.11.1 vérifié. Le serveur seul ne confirme aucune écoute. |
| Reprise sur un second PC | La branche `main` réunit le simulateur et le lanceur Windows. Une nouvelle copie récupère les deux avec le guide de reprise, sans devoir retrouver les branches précédentes. | Sous Windows, 23 tests Python, démonstration du simulateur et deux suites de simulation PowerShell réussis. L’installation de la VM et l’écoute réelle restent à valider. |
| Installation assistée sur Windows | Le lanceur prépare une VM de 4 Go et 2 processeurs, contrôle le téléchargement de Home Assistant OS, configure le réseau en pont, ouvre le serveur puis l’assistant Music Assistant. Chaque foyer crée son compte Home Assistant et connecte son propre abonnement Qobuz. | Téléchargement et extraction du vrai VDI vérifiés. Création et reprise de VM, choix entre plusieurs réseaux, premier accueil, refus et liens testés par simulation PowerShell sous Linux. Les 23 tests Python passent. Tests Windows et lecture réelle à faire. |
| Simulateur local | Le [moteur](pilote/simulation.py) interprète le texte, appelle le relais existant et remplace Home Assistant par deux lecteurs fictifs. Le [serveur local](pilote/simulateur.py) affiche les pièces, les pistes, le volume et les refus. Aucun réglage à déployer. | 14 tests du relais et 9 [tests du simulateur](pilote/test_simulation.py), dont les 172 formulations avec et sans invocation. Parcours vérifié sur Chromium en largeur ordinateur et mobile. |
| Organisation pour deux PC | Le README explique le parcours d’une commande. Le guide de contribution et les consignes Codex expliquent comment passer d’un PC à l’autre sans perdre les changements en cours. | Reprendre la branche publiée et relancer les tests sur la seconde copie. |
| [Pilote initial](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/commit/2e86e1d84f37f648ec0da3d574975779f945b0c0) · Voix | Le modèle français distingue quatre recherches, le volume, le contrôle des pistes et le transfert dans deux pièces. | Correspondance des 26 commandes avec le relais, vérifiée hors ligne. |
| Pilote initial · Lecture et protection du volume | Le relais appelle les services Home Assistant, refuse une destination occupée et impose une limite par pièce. | Tests simulés des deux sens de transfert, des plafonds et des erreurs HTTPS. |
| Pilote initial · Installation | L’étude, le guide et l’archive autonome permettent de tester la musique avant la partie vocale. | Archive extraite et tests hors ligne. Essais matériels en attente. |

Pour chaque évolution, ajoutez en haut du tableau ce qui change, la raison, l’effet pour l’utilisateur et les tests effectués. Précisez les réglages à reprendre si nécessaire. L’[historique Git complet](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/commits/main/) conserve le détail des modifications de fichiers.
