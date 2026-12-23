# Installation du pilote · Echo Dot, Qobuz et Phantom Ultimate

**Version locale personnalisée** — Après la mise à jour, vérifiez dans **Pièces** le plafond de chaque lecteur. Les sorties autorisées dans le profil local peuvent aller jusqu’à 100 %. Si le profil exige une pièce explicite, donnez son nom dans chaque commande vocale. Avant de revenir à la distribution d’origine, ramenez les plafonds à 5 % au plus pour le PC et à 15 % au plus pour les enceintes réseau.

**Pour installer Studio Maison 1.5 dans un nouveau foyer, commencez par le [guide illustré de l’application Windows](BUREAU.md).** L’EXE fournit les outils locaux. Terminez l’accueil de Home Assistant, démarrez Music Assistant et ajoutez une seule source Qobuz disponible. Dans **Installation → Alexa**, autorisez le compte Amazon développeur du foyer puis cliquez sur **Installer la skill**. Vous pouvez associer le serveur sans activer de lecteur Web.

**Pour activer le dialogue en deux temps**, arrêtez le relais et suivez la [mise à jour](BUREAU.md#mise-à-jour). [Synchronisez la sélection](BUREAU.md#commandes-alexa) avec le relais arrêté, même pour un foyer déjà configuré en 1.3 ou 1.4. Vérifiez les phrases, notamment le nom de chaque pièce prononcé seul, puis relancez le relais.

| Objectif | Parcours |
| --- | --- |
| Installer la skill de développement | L’EXE recherche un brouillon compatible ou demande sa création, puis compile le français. Si nécessaire, l’activation se termine au démarrage du relais. En cas d’interruption ou d’homonymie, consultez [Gestion Alexa](BUREAU.md#gestion-alexa) avant de recommencer. Le [parcours manuel](ALEXA.md#installer-ou-réparer-la-skill) reste disponible. |
| Installer les enceintes | Dans [**Pièces**](BUREAU.md#enceintes-du-foyer), ajoutez, renommez ou retirez les pièces de votre choix. La liste de lecteurs de Music Assistant se rafraîchit toutes les 15 secondes sur cette page. Choisissez un lecteur distinct par pièce. Le PC peut servir dans une pièce grâce à Sendspin. |
| Reprendre les noms existants | [Importez les pièces de Home Assistant](BUREAU.md#importer-les-pièces-de-home-assistant), vérifiez les noms proposés et attribuez les lecteurs avant d’enregistrer. L’import ne modifie aucune enceinte. |
| Tester la reconnaissance sans son | Dans [**Commandes Alexa**](BUREAU.md#commandes-alexa), sélectionnez de 1 à 20 pièces et synchronisez la skill de développement avec le relais arrêté. Si l’activation est différée, démarrez le relais. Après compilation, utilisez [**Tester les phrases**](BUREAU.md#tester-la-reconnaissance) et consultez les écarts. |
| Piloter Qobuz depuis la console Amazon | Relancez le [relais Windows](ALEXA-PC.md). Ouvrez la skill dans **Test → Alexa Simulator** puis essayez les phrases affichées dans **Voir les exemples**. Cette étape peut lancer la musique. Aucun déploiement AWS n’est nécessaire. |
| Enchaîner les demandes | Dans [**Conversation**](BUREAU.md#conversation), activez **Enchaîner les commandes** et enregistrez. Dites « Alexa, Studio Maison », puis vos commandes pendant la courte fenêtre d’écoute. |
| Choisir une pièce par Echo | Relais connecté, utilisez [**Détecter un Echo**](BUREAU.md#associer-un-echo), ouvrez Studio Maison sur l’Echo voulu dans les 90 secondes, puis confirmez son nom et sa pièce. |
| Créer une phrase personnelle | Dans [**Raccourcis**](BUREAU.md#raccourcis), choisissez une phrase, une action et une pièce. Enregistrez puis synchronisez cette pièce avec Alexa. Pour l’utiliser hors de la skill, suivez [**Préparer une routine**](BUREAU.md#routines-personnelles) et validez sur le téléphone. |
| Commander un script sans ouvrir la skill | Dans [**Alexa Smart Home**](BUREAU.md#alexa-smart-home), associez Home Assistant puis choisissez les scripts à créer. Exposez-les à Alexa et autorisez le lien avec le compte du foyer. Cette option est distincte du modèle français. |
| Suspendre la musique ou réduire le volume | Dans **Conversation**, choisissez **Pause** ou **Atténuer**, sélectionnez les pièces et réglez le retour automatique. L’interruption commence à l’ouverture de la skill. Pour détecter le mot « Alexa » sur une autre demande, [**Écoute locale**](BUREAU.md#écoute-locale) nécessite un micro et un moteur vocal Windows compatible sur le PC. |
| Contrôler une pièce | Dans [**Lecteur Qobuz**](BUREAU.md#commandes-de-lecture), choisissez une pièce pour régler la sourdine, l’ordre ou la répétition, gérer les favoris et la file ou programmer un arrêt. Les minuteries de 1 à 180 minutes nécessitent le relais automatique en marche. |
| Écouter dans plusieurs pièces | Dans [**Lecteur Qobuz**](BUREAU.md#diffusion-dans-plusieurs-pièces), sélectionnez les pièces. Choisissez les lectures indépendantes ou une file commune pour un groupe permanent de Music Assistant dont les membres correspondent exactement à votre sélection. À la voix, « partout » vise les pièces synchronisées avec Alexa. Chaque lecteur conserve son propre plafond. |
| Finir l’installation | Vérifiez les [plafonds de volume par pièce](BUREAU.md#réglages-disponibles), choisissez le [tunnel rapide ou nommé](BUREAU.md#tunnel-alexa), puis effectuez les [vérifications finales](BUREAU.md#vérifications-finales). Le bilan est silencieux. Écoutez un morceau dans chaque pièce. |
| Tester la logique sans matériel | Le [simulateur](#essai-sans-matériel) traite des commandes fictives, y compris les transferts. |
| Développer depuis les sources | Le [lanceur Windows](#installation-assistée-sur-windows) prépare le serveur et permet un essai dans le navigateur. Vous pouvez ensuite [installer Sendspin et activer le démarrage automatique](ALEXA-PC.md#activer-le-lecteur-autonome). |
| Transférer une file entre deux pièces | L’EXE et la skill synchronisée déplacent la file Qobuz en lecture vers un lecteur indépendant et allumé. L’ancienne file y est remplacée au repos ou en pause, et aussi pendant une lecture si le profil l’autorise. Contrôlez les deux volumes avant l’[essai de transfert](DEVIALET.md#transférer-la-file-avec-studio-maison). |

Le démarrage Windows n’active jamais le micro du PC. L’écoute locale demande votre accord à chaque activation. Elle traite le mot sur le PC et s’arrête lorsque vous réduisez ou fermez la fenêtre. La skill ne reçoit aucun signal universel de réveil de l’Echo. Consultez les [conditions de reprise de la musique](ALEXA-PC.md#pendant-une-interaction).

Les commandes de la console Amazon ont été essayées sur les haut-parleurs du PC. Le diagnostic a reconnu une skill existante en lecture seule. La création sur un nouveau compte, la réparation et le retrait ont été simulés. Le microphone de l’Echo, les routines du foyer, les scripts exposés à Alexa et les [Phantom Ultimate](DEVIALET.md) restent à vérifier sur place. Les exemples d’entités ci-dessous servent au pilote Lambda. Dans l’EXE, choisissez directement les lecteurs disponibles dans **Pièces**.

## Utiliser les scripts Home Assistant

Ce parcours facultatif fournit des commandes fixes. Pour rechercher librement une musique ou demander le titre en cours, utilisez la skill Studio Maison. La skill **Home Assistant Smart Home** sert, elle, à rendre les scripts choisis accessibles depuis Alexa.

1. Dans **Alexa Smart Home → Accès**, vérifiez l’adresse privée du serveur associé et le port **80** ou **8123**. Créez un jeton longue durée dédié dans le profil administrateur Home Assistant. Sur un réseau de confiance uniquement, autorisez l’envoi et la conservation du jeton, puis sélectionnez **Associer Home Assistant**. Windows le protège par DPAPI dans votre profil. Le transport local HTTP et WebSocket est en clair. Ce jeton reste nécessaire pour l’écoute des scripts, contrairement au jeton ponctuel d’import des noms.
2. Ouvrez **Scripts → Actualiser l’aperçu**. Cochez uniquement les actions souhaitées puis cliquez sur **Synchroniser la sélection**. Les raccourcis déjà définis sont prioritaires sur les commandes de même action et de même paramètre dans une pièce. Les conflits signalés doivent être examinés. Ne modifiez pas les scripts dans Home Assistant pendant une synchronisation.
3. Dans **Liaison Alexa**, réutilisez la liaison existante ou suivez [le guide Nabu Casa](https://support.nabucasa.com/hc/en-us/articles/25619363899677-Configuring-Amazon-Alexa-to-work-with-Home-Assistant). Home Assistant Link peut nécessiter un abonnement. Dans **Paramètres → Assistants vocaux → Exposer**, choisissez les scripts autorisés. Activez **Home Assistant Smart Home** sur le téléphone, confirmez la liaison et lancez la découverte des appareils.
4. Démarrez le relais 1.5. Le PC ouvre une connexion sortante vers le [WebSocket de Home Assistant](https://developers.home-assistant.io/docs/api/websocket/). Vérifiez **Écoute des scripts active** puis testez à très faible volume. Les scripts transmettent un événement de commande au relais. Il vérifie la destination et le plafond du lecteur avant exécution. Ne publiez pas l’interface Home Assistant par le tunnel de la skill.
5. Après une modification de pièce ou de raccourci, relisez l’aperçu. **Vérifier et réparer** présélectionne des corrections à confirmer. Un script modifié hors de Studio Maison est protégé. Retirez les anciens scripts gérés explicitement avec **Entretien → Retirer la sélection** avant de choisir **Oublier l’accès** et de révoquer le jeton dans Home Assistant. L’oubli seul laisse les scripts dans Home Assistant.

La désactivation de Studio Maison dans **Gestion Alexa** conserve le brouillon. Pour couper aussi les commandes hors de cette skill, retirez les scripts exposés et les routines depuis leurs applications respectives.

| Nom provisoire | Destination réseau attendue | Exemple d’entité Home Assistant |
| --- | --- | --- |
| Salon | Paire stéréo de Phantom Ultimate 108 dB | `media_player.salon_ma` |
| Cuisine | Phantom Ultimate 98 dB seule | `media_player.cuisine_ma` |

Dans le pilote Lambda à deux zones, la commande désigne la pièce indépendamment de l’emplacement du microphone. Pour utiliser d’autres noms avec ce pilote, modifiez les phrases et les réponses dans le code en conservant les identifiants internes des intentions et des variables, puis reconstruisez le modèle. Les noms d’entités ci-dessus sont fictifs. Dans l’EXE Windows, changez les noms dans **Pièces** et resynchronisez Alexa sans modifier le code.

## Assistant de configuration des foyers

Ce formulaire Web facultatif à cinq étapes sert au développement et à la préparation des variables Lambda. L’EXE Windows possède son propre parcours. Le formulaire Web ne détecte pas les enceintes, ne crée pas la paire stéréo et n’applique pas le profil à l’EXE.

Depuis la copie locale, ouvrez `Configurer-foyer.cmd` sous Windows ou `pilote/foyer.html` dans le navigateur. Vous pouvez aussi lancer `py -3 -B pilote/simulateur.py --foyer` pour ouvrir l’assistant sur la boucle locale. Fermez alors le serveur avec **Ctrl+C** après utilisation. Les profils sont créés et lus dans le navigateur.

1. **Foyer** — Donnez un nom sans adresse personnelle. Choisissez le PC si vous n’avez pas les enceintes. Il est possible de reprendre le profil plus tard.
2. **Musique** — Vérifiez l’adresse de Home Assistant sur la console de votre VM. L’assistant accepte `http://homeassistant.local`, `http://localhost` et les adresses IPv4 privées en HTTP, ports 80 et 8123. Ouvrez uniquement le serveur de votre foyer. Si l’application Music Assistant est déjà démarrée, ouvrez-la puis rattachez le serveur existant dans l’intégration. Saisissez les identifiants Qobuz dans Music Assistant uniquement. Cochez l’écoute après avoir entendu un titre de cette source.
3. **Enceintes** — En mode PC, vérifiez la sortie Windows. En mode Phantom, entrez deux entités Music Assistant distinctes. Les plafonds proposés pour la skill démarrent à 5 % et sont réglables de 1 à 15 % dans l’assistant. Avant la première lecture, vérifiez le volume réel dans les deux pièces. Suivez les [essais sur place](DEVIALET.md).
4. **Alexa** — Les [tests du modèle français](ALEXA.md) sont indépendants des enceintes. Avec les deux zones, vous pouvez préparer en plus l’identifiant de la skill et le domaine HTTPS public du foyer. Seule la syntaxe est vérifiée. Le domaine doit appartenir au foyer et être vérifié avant toute utilisation avec des jetons.
5. **Récapitulatif** — Enregistrez le profil JSON dans un dossier privé. Pour reprendre, utilisez **Ouvrir un profil**. Pour une autre installation, choisissez **Nouveau foyer**. L’export Lambda produit un autre JSON contenant les six variables de la section 4, à reporter dans la fonction dédiée au foyer. Aucun compte n’est créé, aucun service n’est déployé par cet export. Gardez les deux fichiers hors du dépôt et des dossiers partagés.

## Installation assistée sur Windows

Cette procédure concerne le kit de développement extrait depuis les sources. Si vous avez choisi StudioMaison.exe, continuez directement dans [son assistant](BUREAU.md#première-installation). Le kit installe le serveur et permet un essai d’écoute dans le navigateur, indépendamment de la skill Alexa, du simulateur et des services AWS. Le [mode d’emploi court](LIRE-AVANT.txt) décrit les manipulations.

### Avant de lancer

- Windows 10 ou 11 x64 sur processeur Intel ou AMD, virtualisation activée, au moins 8 Go de RAM pour ce profil. Le kit affecte 4 Go et 2 processeurs virtuels à Home Assistant OS. Comptez au moins 8 Go libres au départ, idéalement 35 Go ou plus à terme pour le disque dynamique.
- Utilisez un réseau domestique de confiance. La machine virtuelle obtient sa propre adresse par DHCP sur ce réseau. Le serveur est accessible aux appareils de ce réseau. Créez immédiatement le compte propriétaire. N’activez pas l’accès distant pour ce test. Si Windows 10 ne reçoit plus de correctifs de sécurité, privilégiez un système maintenu pour une installation permanente.
- Le PC peut perdre le réseau quelques secondes pendant l’installation des pilotes VirtualBox. Enregistrez le travail en cours. Si vous avez déjà une installation Home Assistant que vous souhaitez conserver, ajoutez-y directement Music Assistant. Le kit crée une autre machine isolée et ne migre pas vos données.

### Un lancement, puis la configuration des comptes

1. Dans le dossier extrait, lancez [Installer-Studio.cmd](Installer-Studio.cmd) depuis votre session habituelle. Le [script PowerShell](windows/Studio-Maison.ps1) est prévu pour Windows PowerShell 5.1 x64. Il vérifie les ressources et utilise VirtualBox 7.x, ou propose son installation via WinGet. Sans WinGet, il utilise le paquet Oracle de secours dont il vérifie l’empreinte et la signature. Acceptez les demandes Windows uniquement pour les logiciels attendus. Après un redémarrage demandé par Windows, relancez le même fichier.
2. Le kit associe une carte physique active à son pont VirtualBox. S’il en trouve plusieurs, choisissez celle de votre réseau domestique. Il télécharge [Home Assistant OS 18.4 x64 pour VirtualBox](https://github.com/home-assistant/operating-system/releases/tag/18.4), vérifie l’empreinte SHA-256 du ZIP avant extraction et clone le disque pour la VM. Il active EFI et le contrôleur SATA. Conservez le dossier `%LOCALAPPDATA%\StudioMaison` hors du dépôt. Le script ne remplace ni une machine homonyme ni un disque existant.
3. La VM démarre dans la fenêtre VirtualBox. Le kit recherche l’adresse privée correspondant à sa carte réseau, puis reconnaît l’accueil de Home Assistant via le point d’accès public local `/api/onboarding` ou la page principale sur le port 80 ou 8123. Si nécessaire, recopiez l’IPv4 affichée dans la console de **StudioMaison-HA**. La préparation initiale peut durer 20 minutes. Si l’adresse manque, vérifiez le pont et le DHCP. Essayez [homeassistant.local](http://homeassistant.local/) ou [le port 8123](http://homeassistant.local:8123/) en vérifiant que c’est bien la nouvelle machine.
4. Dans le navigateur, créez le propriétaire de Home Assistant et terminez l’accueil. **Attendez de voir le tableau de bord**, puis revenez dans la fenêtre du lanceur et appuyez sur Entrée. La page d’ajout de l’[intégration Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) permet d’installer et de démarrer l’application officielle. Laissez cette option cochée, validez et terminez la configuration dans le nouvel onglet. Si le lien ne fonctionne pas, suivez **Paramètres → Appareils et services → Ajouter une intégration → Music Assistant**. Certains menus varient selon la version.
5. Ouvrez **L’expérience complète de Music Assistant**. Dans **Paramètres → Musique → Ajouter une source musicale → Qobuz**, saisissez le compte de streaming uniquement dans l’interface de Music Assistant. Le [fournisseur Qobuz](https://music-assistant.io/music-providers/qobuz/) est communautaire et non officiel. Vérifiez le partage de la source si d’autres utilisateurs accèdent à cette installation. Attendez la synchronisation initiale.
6. Sur le PC qui doit diffuser le son, choisissez **Lecteurs → Lire sur cet appareil → Activer**, puis **Cet appareil**. Sinon, dans **Paramètres → Profil → Cet appareil → Lecteur Web**, activez le [lecteur intégré Sendspin](https://music-assistant.io/player-support/sendspin/#the-web-player). Le navigateur utilise la sortie audio de Windows. Aucune carte son virtuelle supplémentaire n’est requise. Laissez cet onglet ouvert.

### Valider la lecture

Dans le sélecteur de lecteurs, vérifiez que la barre du bas affiche **Cet appareil** (*This device*). Si une TV est sélectionnée automatiquement, changez de lecteur avant de démarrer. Sur une installation neuve, le volume du lecteur Web peut être à 100 %. Baissez-le d’abord. Dans l’interface anglaise, choisissez **Play on this device → Enable**. Gardez cet onglet ouvert sur le PC qui doit diffuser le son.

Réglez Windows à faible volume. Recherchez un album absent des favoris, vérifiez la source Qobuz puis testez Lecture, Pause, Reprendre et Titre suivant. Si le compteur avance en silence, vérifiez le lecteur, le mélangeur Windows et l’onglet du navigateur. Si la lecture ne démarre pas, ajoutez temporairement Radio Browser et écoutez une station sur le même lecteur. Si la radio fonctionne, vérifiez l’abonnement et la connexion Qobuz.

Cliquez sur l’indicateur de qualité du titre en cours pour comparer la source, les traitements et la sortie. Un flux Qobuz haute résolution peut être rééchantillonné avant le navigateur. Les informations affichées ne mesurent pas la sortie analogique du PC.

Le menu **2** ouvre l’application déjà installée, **3** ses sources, **4** le réglage de l’appareil et **5** les intégrations Home Assistant. Les liens directs peuvent varier selon les versions. Vous pouvez toujours passer par la barre latérale de Home Assistant. **Q** quitte le lanceur. Pour arrêter la VM, utilisez le menu d’arrêt de Home Assistant. Le prochain lancement reprend la machine existante. Pour une installation interrompue en cours de création, le lanceur s’arrête si les marqueurs d’identité et de configuration manquent. N’effacez pas le disque pour contourner ce contrôle.

### Vérifications techniques

Si VirtualBox est déjà installé et que le diagnostic signale `VBoxSDS` désactivé, vérifiez le service Oracle VirtualBox dans **Services** sous Windows. Sur un PC personnel où vous administrez VirtualBox, réglez ce service sur **Manuel** puis relancez. Le lanceur ne modifie pas les services. Une VM déjà créée par ce kit est reprise via son identifiant et son disque. Une installation sur un second PC de développement ne nécessite pas de deuxième VM sur le même réseau.

Le contrôle local `powershell.exe -NoProfile -File .\windows\Studio-Maison.ps1 -Diagnostic` ne démarre pas la VM. Le script du projet est non signé. Windows peut marquer les fichiers extraits comme provenant d’Internet. Si Windows bloque le script, vérifiez sa provenance et les règles de votre PC. Sur votre propre PC, après vérification des sources, vous pouvez ouvrir **Propriétés** du ZIP téléchargé, choisir **Débloquer** si proposé et extraire à nouveau le dossier avant de lancer le kit. Sur un PC géré, respectez la politique de votre organisation. L’[installation manuelle officielle](https://www.home-assistant.io/installation/windows/) est aussi possible. Le lanceur utilise une politique RemoteSigned limitée à son processus et ne modifie pas la configuration permanente.

- [Image HAOS x64](https://github.com/home-assistant/operating-system/releases/download/18.4/haos_ova-18.4.vdi.zip) de cette version du kit, SHA-256 `e46c3b9bcf437ff56e5905b29e92ebaef4a50dac376eb8d919c29fbcea33b7be`. Les mises à jour ultérieures se font dans Home Assistant. Le manifeste stable distingue les versions pour machines virtuelles et pour Raspberry Pi.
- [VirtualBox de secours](https://github.com/microsoft/winget-pkgs/blob/master/manifests/o/Oracle/VirtualBox/7.2.24/Oracle.VirtualBox.installer.yaml) pour les machines sans WinGet. Si besoin, installez le [redistribuable Microsoft Visual C++ x64](https://aka.ms/vs/17/release/vc_redist.x64.exe).
- Les scénarios `windows/Tests-Machine.ps1` et `windows/Tests-Connexion.ps1` simulent les opérations avec des données fictives. Ils sont exécutables avec PowerShell sans module externe. Ils ne démarrent pas VirtualBox et ne se connectent à aucun compte.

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

Le moteur compare les phrases au fichier `fr-FR.json`, construit une requête fictive et exécute le gestionnaire Python du pilote Lambda. Les deux lecteurs en mémoire remplacent Home Assistant. La recherche d’un titre crée une seule piste. Celle d’un artiste, d’un album ou d’une playlist en crée trois. Les changements de piste se font à la demande. Les commandes acceptées suivent les formulations du modèle et les volumes de 0 à 15 peuvent s’écrire en lettres ou en chiffres.

Le serveur écoute uniquement sur cet ordinateur. Les onglets d’un même serveur partagent les mêmes deux pièces. Les données disparaissent à l’arrêt. Les réglages du vrai foyer et les mots de passe restent inutilisés. **Ne pas saisir d’identifiants.** Déployer uniquement le fichier du relais à l’étape 4. Le serveur local n’est pas destiné à être exposé sur Internet.

Pour voir un scénario automatique sans navigateur ni serveur, lancer `python3 pilote/simulateur.py --demo`. L’option `--sans-navigateur` démarre le serveur et affiche son adresse sans ouvrir de fenêtre. Remplacer `python3` par `py -3` sous Windows si nécessaire.

## 1. Vérifier la musique sans Alexa ni accès entrant

Cette étape nécessite une connexion Internet pour Qobuz. Les points 1 à 6 sont utiles pour tester les enceintes avec Music Assistant. Les points 7 et 8 préparent le pilote Lambda. Dans l’EXE, revenez à [**Pièces**](BUREAU.md#enceintes-du-foyer) après le point 6.

1. Dans l’application Devialet, vérifier que les deux 108 dB forment déjà une paire. Démarrer à un niveau sonore très bas dans chaque pièce. Noter les versions du micrologiciel.
2. Sur un PC disponible, essayer [Home Assistant OS](https://www.home-assistant.io/installation/) dans une machine virtuelle avec carte réseau en **mode pont**. Éviter la mise en veille, le Wi-Fi invité, le NAT de la machine virtuelle et l’isolation des clients. Ne pas écraser le système du PC. Pour un équipement dédié, prévoir un système 64 bits récent et de préférence 4 Go de RAM ou plus. Un Raspberry Pi 4 ou plus récent peut aussi convenir. [Prérequis réseau et matériel](https://music-assistant.io/installation/).
3. Dans Home Assistant (HA), ajouter l’intégration [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) et installer l’application serveur officielle. Si le serveur est déjà installé, rattacher l’intégration HA à cette instance.
4. Dans Music Assistant (MA), activer [Qobuz](https://music-assistant.io/music-providers/qobuz/) avec l’abonnement du foyer. Utiliser uniquement Qobuz comme source musicale et une bibliothèque de test vide au départ. Le pilote Lambda recherche un nom dans les sources de MA. Si vous ajoutez d’autres catalogues, une autre édition ou un autre fournisseur pourra gagner la recherche. L’EXE limite ses recherches à l’instance Qobuz associée. Vérifier la provenance du résultat dans MA. Les favoris peuvent être synchronisés avec Qobuz.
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

**Parcours Lambda uniquement, jusqu’à la fin du guide.** Pour le relais Windows, laissez Home Assistant sur le réseau privé et configurez uniquement le [tunnel du relais Alexa](BUREAU.md#tunnel-alexa). Ne remplacez pas la destination de la skill utilisée par l’EXE avec celle d’un autre déploiement.

Une skill est une extension vocale d’Alexa. La voie proposée suit la [configuration d’une skill Alexa personnalisée](https://www.home-assistant.io/integrations/alexa.intent/) pour le compte développeur, la région, le déclencheur et la liaison du compte. Le relais fourni appelle ensuite l’[API REST de HA](https://developers.home-assistant.io/docs/api/rest/) directement. Il remplace l’exemple de relais de cette page. Il ne demande ni bloc `intent_script`, ni intégration de lecture sur les Echo, ni clé Qobuz dans Lambda.

- Réserver cette installation à un **seul foyer**. Créer un utilisateur Home Assistant dédié non administrateur, distinct des administrateurs, et protéger les comptes. Un utilisateur standard peut encore agir sur d’autres entités HA. Privilégier une instance dédiée à l’audio si le logement contient des appareils sensibles.
- Prévoir un nom DNS public stable et un accès HTTPS sur le port 443 avec certificat valide et renouvelé. Par exemple, un nom dynamique et un serveur mandataire inverse correctement sécurisé. Respecter les [réglages HTTP de HA](https://www.home-assistant.io/integrations/http/) pour les mandataires de confiance. Restreindre les routes au nécessaire quand c’est possible, avec les pages et ressources requises pour la connexion OAuth. Ne pas publier les ports bruts 8123 ou 8095, les flux audio, les interfaces Devialet ou les jetons. Ne jamais ignorer une erreur de certificat.
- Depuis un réseau mobile extérieur, vérifier que la page de connexion HTTPS du bon foyer s’affiche et que l’API sans authentification refuse l’accès. Un réseau derrière une adresse partagée de l’opérateur (CGNAT) peut nécessiter un accès entrant adapté ou un relais sécurisé existant. Si cet accès n’est pas disponible, conserver le test local. L’option vocale par Lambda en dépend.
- Prévoir les coûts éventuels de DNS, d’hébergement, d’électricité et d’AWS. Vérifier les [conditions de facturation Lambda](https://aws.amazon.com/lambda/pricing/) et configurer des alertes. Aucun abonnement Home Assistant Cloud, Roon ou service d’IA n’est requis par ce code.

## 4. Créer la skill personnelle en français

1. Ouvrir la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask) avec le **compte Amazon des Echo du foyer**. Pour reprendre le projet sur le même compte, sélectionner **Studio Maison**. Pour un autre foyer, créer une skill **Custom**, langue **French (FR)**, hébergement **Provision your own**. Relever le Skill ID. Vérifier que l’Echo utilise le français de France.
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
| Transfère la musique dans la cuisine | Dans ce pilote Lambda, déplace la file du salon vers la 98 dB |
| Arrête la musique dans la cuisine | Arrêt du lecteur, sans extinction matérielle |

Après chaque commande la session se ferme. « Alexa, stop » seul peut agir sur l’Echo. Le pilote demande la pièce et le type de contenu avant le nom recherché pour limiter les ambiguïtés. Les titres uniquement numériques et certains signes sont écartés pour éviter leur interprétation comme identifiant local ou chemin de fichier. En cas d’homonyme, le résultat choisi par MA peut différer. Tester le titre dans MA avant de modifier le modèle Alexa.

## 6. Vérifier avant de dupliquer

- Le relais vérifie le Skill ID, le jeton du compte, les deux identifiants statiques et le volume annoncé. Une demande de volume absolu au-dessus du plafond est refusée. Les démarrages sont bloqués si le volume est inconnu ou excessif. Un lecteur arrêté qui n’annonce aucun volume peut nécessiter un premier lancement manuel à bas niveau.
- Le transfert exige une source en lecture et une destination libre. Une zone indiquée comme groupée avec une autre est refusée. Les commandes manuelles externes et les changements simultanés peuvent échapper à ces vérifications. Le plafond de la skill ne constitue pas un limiteur matériel.
- Sur le relais Windows, après la mise à jour du dialogue, arrêter le relais et synchroniser les pièces existantes dans **Commandes Alexa** puis relancer le relais. Vérifier les noms seuls dans le test vocal. Pour commander en deux temps, dire « Bureau », attendre la question et donner le titre ou l’artiste.
- La confirmation orale indique que la demande a été envoyée. Avec le relais Windows, si Alexa attend encore la confirmation du démarrage, attendre une quinzaine de secondes et vérifier le lecteur avant de répéter. Une recherche Qobuz trop longue ne nécessite pas à elle seule de redémarrer la machine virtuelle.
- Essayer deux titres absents des favoris, deux artistes, deux albums, puis la pause, la reprise, le titre suivant et les deux transferts. Vérifier le refus de volume **uniquement dans les tests simulés**. Répéter les essais de lecture après mise en veille et redémarrage du PC. Ne pas expérimenter un niveau dangereux sur une vraie enceinte.
- Pour chaque autre foyer, réutiliser seulement les fichiers et les étapes. Utiliser le compte Amazon, les droits Qobuz, le serveur, le nom HTTPS, les entités, l’application et les autorisations propres au foyer. Vérifier qu’une commande de A n’a aucun effet chez B. Pour retirer le pilote, désactiver la skill, révoquer la liaison dans HA, supprimer le déclencheur et fermer l’accès distant devenu inutile.
- Pour une diffusion à d’autres utilisateurs sans compte développeur, étudier la certification, les règles musicales d’Amazon, les droits Qobuz et la séparation des comptes. Le mode de développement personnel ne fournit pas un service commercial distribué.

## Sources communautaires

[Music Assistant Alexa Voice](https://github.com/Shaffer-Softworks/music-assistant-alexa-voice) est une piste pour piloter des lecteurs MA. Son modèle fourni est en anglais. [Alexa HA Assist Bridge](https://github.com/foXaCe/alexa-ha-assist-bridge/blob/main/skill-package/interactionModels/custom/fr-FR.json) donne un exemple français de saisie libre. Le pilote ici utilise ses propres intentions et son propre relais. La documentation du [lecteur Alexa dans MA](https://music-assistant.io/player-support/alexa/) concerne la lecture sur les Echo.

Le [fournisseur Qobuz de MA](https://github.com/music-assistant/server/blob/2.11.0/music_assistant/providers/qobuz/__init__.py) est signalé [non officiel](https://github.com/music-assistant/server/blob/2.11.0/music_assistant/strings.json). L’[intégration HA Devialet](https://www.home-assistant.io/integrations/devialet/) ne liste que Phantom I et II parmi les modèles testés. Aucun fonctionnement de bout en bout n’est certifié pour les Ultimate dans les sources étudiées.
