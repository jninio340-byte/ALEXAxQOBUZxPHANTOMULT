# Installer Studio Maison 1.5 sur un PC Windows

**[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.5.0/StudioMaison.exe)** · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.5.0/StudioMaison.exe.sha256) · [Version publiée](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/tag/v1.5.0)

**Écoutez Qobuz sur le PC, sur une enceinte réseau ou dans plusieurs pièces.** Studio Maison installe ses outils, accompagne la création du serveur et relie votre skill Alexa à Music Assistant. Vous validez vos comptes et choisissez où la musique doit sortir. Le navigateur peut ensuite être fermé.

| Votre objectif | Où aller |
| --- | --- |
| Passer à la 1.5 | [Conserver le foyer existant](#mise-à-jour) |
| Installer ou vérifier la skill de développement | [Installation Alexa](#4-alexa) et [Gestion Alexa](#gestion-alexa) |
| Donner une commande fixe sans ouvrir Studio Maison | [Alexa Smart Home](#alexa-smart-home) ou [Routines personnelles](#routines-personnelles) |
| Préparer un nouveau PC | [Installation en six étapes](#première-installation) |
| Voir les enceintes Wi-Fi ou Ethernet | [Enceintes du foyer](#enceintes-du-foyer) |
| Utiliser une adresse Cloudflare fixe | [Tunnel Alexa](#tunnel-alexa) |
| Récupérer les noms de Home Assistant | [Importer les pièces](#importer-les-pièces-de-home-assistant) |
| Apprendre les noms de pièces à Alexa | [Commandes Alexa](#commandes-alexa) |
| Vérifier la reconnaissance sans jouer de musique | [Tester les phrases](#tester-la-reconnaissance) |
| Couper le son, ajouter un titre ou programmer un arrêt | [Commandes de lecture](#commandes-de-lecture) |
| Parler sans répéter le nom de la skill | [Conversation](#conversation) et [Raccourcis](#raccourcis) |
| Définir la pièce d’un Echo Dot | [Associer un Echo](#associer-un-echo) |
| Interrompre la musique quand on dit « Alexa » au PC | [Écoute locale](#écoute-locale) |
| Diffuser un titre dans plusieurs pièces | [Sélection et file commune](#diffusion-dans-plusieurs-pièces) |
| Changer la sortie, le compte ou le démarrage | [Réglages disponibles](#réglages-disponibles) |
| Vérifier que le foyer est prêt | [Vérifications finales](#vérifications-finales) |
| Résoudre un blocage | [Dépannage](#dépannage) |

## Avant de commencer

- **PC** — Windows 10 ou 11 x64, .NET Framework 4.8, virtualisation activée, au moins 8 Go de RAM et 8 Go libres pour la création du serveur. Prévoyez de préférence 35 Go ou plus à terme. La machine virtuelle (VM) reçoit 4 Go de RAM et deux processeurs virtuels.
- **Réseau** — Utilisez le réseau domestique de confiance et une connexion Internet. La VM utilise une carte réseau en mode pont. Évitez le Wi-Fi invité qui isole les appareils.
- **Comptes** — Prévoyez un abonnement Qobuz avec streaming et un compte Amazon développeur pour la skill, l’extension vocale du foyer. L’association dans l’EXE demande son identifiant. Vous pouvez déjà tester Qobuz dans Music Assistant avant l’étape Alexa.
- **Séparation des foyers** — Copiez uniquement l’EXE. Chaque foyer utilise son propre PC, ses comptes et sa skill. Ne transférez ni le dossier de données ni le disque de la VM. Renommer le foyer sur un PC déjà associé ne crée pas un nouveau profil.

Le programme inclut Python, Node.js, ASK CLI, Sendspin et Cloudflared. Il télécharge VirtualBox si nécessaire et l’image de Home Assistant OS lors de la préparation du serveur. VirtualBox peut demander les droits administrateur, interrompre brièvement le réseau ou demander un redémarrage. L’application Windows n’est pas signée par un éditeur. Utilisez la version publiée ci-dessus et respectez les règles de sécurité du PC.

<details>
<summary>Vérifier le téléchargement avant de lancer l’EXE</summary>

Dans le dossier de téléchargement, ouvrez PowerShell et exécutez la commande suivante.

~~~powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\StudioMaison.exe
~~~

Comparez la valeur de **Hash** à la première chaîne du [fichier d’empreinte de la version 1.5.0](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.5.0/StudioMaison.exe.sha256), sans tenir compte des majuscules. Si elles diffèrent, ne lancez pas le fichier.

</details>

## Mise à jour

1. Dans la copie qui gère actuellement Alexa, arrêtez le relais et attendez son arrêt. Si vous passez des scripts du dépôt à l’EXE, désactivez aussi le démarrage automatique de la copie source. Ne lancez jamais deux relais pour la même skill.
2. Quittez Studio Maison et ouvrez le nouvel EXE depuis votre dossier de téléchargement, hors du dossier d’installation. L’EXE conserve la version précédente lors du remplacement et réutilise le profil Windows. La version 1.5 reprend les pièces, les plafonds, les raccourcis et les préférences de conversation du profil associé. Un ancien profil avec le lecteur du PC seul conserve le salon à 5 %.
3. Vérifiez les lecteurs dans **Pièces**. Pour activer le choix de pièce en deux temps, synchronisez la sélection dans [Commandes Alexa](#commandes-alexa) avec le relais arrêté, même si les pièces et raccourcis sont inchangés. Contrôlez le résultat dans **Gestion Alexa → Vérifier Alexa**.
4. Relancez le relais depuis la version 1.5, vérifiez le démarrage dans **Réglages** et utilisez [Tester les phrases](#tester-la-reconnaissance). Terminez par **Diagnostic → Tester le foyer**.

5. Ouvrez [Conversation](#conversation). Choisissez si Alexa doit attendre une autre commande et si Studio Maison doit suspendre ou atténuer la musique. **Le microphone local reste coupé par défaut.**

**Évitez de réassocier un serveur qui fonctionne.** Le bouton **Réassocier le serveur** remplace le profil local. Il faut alors refaire les associations audio, les pièces et le tunnel fixe.

## Première installation

Ouvrez **StudioMaison.exe → Installer et ouvrir**. Retrouvez ensuite **Studio Maison** dans le menu Démarrer. Sur un PC déjà associé, l’application ouvre le tableau de bord. Pour reprendre une étape, sélectionnez **Installation** dans la barre latérale.

![Les six étapes de Studio Maison sur un foyer de démonstration](docs/installation.png)

### 1. Foyer

Indiquez un nom court, par exemple « Maison », puis cliquez sur **Continuer** pour l’enregistrer. Ce nom identifie l’installation dans l’application Windows.

### 2. Serveur

1. Cliquez sur **Vérifier le PC**. Si plusieurs cartes sont proposées, sélectionnez celle du réseau domestique.
2. Choisissez **Installer le serveur** et validez l’installation Oracle si elle est proposée. Si la VM du kit existe, choisissez **Reprendre le serveur**.
3. Restez sur cet écran pendant la détection. Le premier démarrage peut prendre 20 minutes. Si l’adresse manque, utilisez **Détecter la VM**. Attendez l’adresse IPv4 privée du serveur et vérifiez le port proposé, 80 ou 8123.

Si le foyer dispose déjà de Home Assistant et de Music Assistant, utilisez leur IPv4 privée commune et le bon port. Sans VM du kit sur ce PC, l’EXE conserve cette adresse et vérifie l’identité de Music Assistant avant d’utiliser ses accès. Le serveur externe doit rester allumé et joignable sur le port 8095. Réservez son adresse dans le routeur. Si une VM du kit est enregistrée, le démarrage reprend celle-ci.

### 3. Qobuz

1. **Ouvrir Home Assistant** — Sur une nouvelle installation, créez immédiatement le compte propriétaire local et terminez l’accueil jusqu’au tableau de bord.
2. **Ajouter l’intégration** — Choisissez Music Assistant, installez et démarrez l’application officielle ou sélectionnez l’instance déjà détectée. Si le lien ne fonctionne pas, suivez **Paramètres → Appareils et services → Ajouter une intégration → Music Assistant** dans Home Assistant.
3. **Ouvrir Music Assistant** — Choisissez l’expérience complète. Dans **Paramètres → Musique → Ajouter une source musicale**, choisissez Qobuz et saisissez les identifiants dans Music Assistant uniquement.
4. Laissez **une seule source Qobuz disponible**. Pour une enceinte réseau, vérifiez qu’elle est visible dans **Paramètres → Lecteurs**. Vous pouvez faire un premier essai à faible volume dans Music Assistant. L’activation du lecteur Web est facultative depuis la version 1.1.

### 4. Alexa

1. Cliquez sur **Connexion Amazon** et autorisez ASK CLI dans le navigateur avec le compte développeur utilisé par les Echo du foyer. Confirmez la connexion dans la fenêtre Amazon, puis répondez non à la proposition de lier AWS. Le mode Windows utilise son propre relais.
2. Revenez dans Studio Maison. Cliquez sur **Installer la skill** et confirmez. L’application vérifie le compte, cherche le brouillon français et le réutilise s’il est compatible. En l’absence de brouillon, elle demande à Amazon d’en créer un. L’identifiant confirmé est repris dans l’assistant.
3. Attendez la compilation. L’activation de la version de développement peut se terminer au premier démarrage du relais si Amazon exige que l’adresse HTTPS soit en place. Poursuivez alors les étapes **Audio** et **Démarrage**. Un compte, une organisation développeur et une skill française par foyer simplifient l’installation.

![Installation de la skill dans la quatrième étape de Studio Maison](docs/installation-alexa.png)

Ce parcours utilise les API Amazon de [création de skill](https://developer.amazon.com/en-US/docs/alexa/smapi/skill-operations.html) et d’[activation de la version de développement](https://developer.amazon.com/en-US/docs/alexa/smapi/skill-enablement.html). La skill reste privée sur le compte développeur. L’installation ne publie rien sur le Store et ne crée pas de compte Amazon.

<details>
<summary>Si Amazon demande une création manuelle</summary>

En cas de refus, lisez d’abord **Gestion Alexa → Vérifier Alexa**. Si une tentative a été interrompue, recherchez le brouillon dans la [console développeur](https://developer.amazon.com/alexa/console/ask) avant toute nouvelle création. Une réponse manquante ne prouve pas l’absence du brouillon.

Dans **Configuration manuelle**, cliquez sur **Retrouver ma skill**. En l’absence confirmée de brouillon, choisissez **Créer une skill**. Dans la console, sélectionnez **Studio Maison**, **French (FR)**, **Music & Audio**, **Custom**, **Provision your own**, puis **Start from Scratch**. Revenez dans l’application, retrouvez la skill ou saisissez son **Skill ID**, puis cliquez sur **Configurer et compiler**. Ne remplacez pas le modèle d’une autre skill.

</details>

### 5. Audio

Cliquez sur **Associer le serveur**, puis validez la connexion dans le navigateur. Choisissez ensuite le parcours qui correspond à votre foyer.

| Où écouter | Comment procéder |
| --- | --- |
| Sur ce PC | Sous **Sortie audio Windows**, cliquez sur **Détecter**, choisissez vos haut-parleurs puis **Associer cette sortie**. Le lecteur autonome Sendspin devient la sortie du salon. |
| Uniquement sur des enceintes réseau | Cliquez sur **Choisir les enceintes**. Créez les pièces de votre choix dans [Pièces](#enceintes-du-foyer). Vous pouvez laisser la sortie Windows vide. |
| Sur le PC et des enceintes réseau | Associez la sortie du PC, puis choisissez **Ce PC** dans une pièce. Associez un autre lecteur à chacune des autres pièces. |

<details>
<summary>Voir les deux choix de l’écran Audio</summary>

![Association du serveur, choix des enceintes et détection de la sortie Windows](docs/sortie-windows.png)

</details>

### 6. Démarrage

1. **[Synchronisez les commandes Alexa](#commandes-alexa)** pour activer le modèle du foyer, y compris si vous n’avez qu’un salon. Pour une adresse fixe, suivez [Tunnel Alexa](#tunnel-alexa) avant de démarrer. Sans domaine, le tunnel temporaire fonctionne par défaut.
2. Cliquez sur **Activer** pour les prochaines ouvertures de session Windows, puis sur **Démarrer le relais** pour cette session. Confirmez la liaison de la skill de développement du foyer.
3. Restez sur **Démarrage** jusqu’au [test automatique](#vérifications-finales). Consultez le détail sous les boutons de démarrage.

Le PC doit rester allumé, connecté au réseau, avec la session Windows du foyer ouverte. Le démarrage ne lance aucun morceau. Vous pouvez fermer Studio Maison et le navigateur pour les commandes de la skill. L’option **Écoute locale** exige que la fenêtre reste ouverte et non réduite.

## Enceintes du foyer

**Une nouvelle enceinte apparaît dans la liste des lecteurs disponibles.** Vous décidez du nom de la pièce et de son plafond. Une détection ne peut pas modifier la destination d’une commande à votre place.

1. Allumez les enceintes sur le même réseau domestique que Music Assistant. Pour les Phantom, préparez la paire stéréo des 108 dB dans l’application Devialet et laissez la 98 dB indépendante. Consultez le [protocole d’essai Phantom Ultimate](DEVIALET.md).
2. Dans **Music Assistant → Paramètres → Lecteurs → Prise en charge des lecteurs** (*Settings → Players → Player support*), activez le protocole compatible. Selon le matériel, utilisez [AirPlay](https://www.music-assistant.io/player-support/airplay/), [Google Cast](https://www.music-assistant.io/player-support/google-cast/), [DLNA](https://www.music-assistant.io/player-support/dlna/) ou Sonos. Terminez tout appairage demandé. La découverte peut prendre plusieurs minutes.
3. Dans **Studio Maison → Pièces**, l’inventaire se rafraîchit à l’ouverture puis toutes les 15 secondes quand la page est visible. **Actualiser les lecteurs** permet de le relancer. Le compteur **+1** indique par exemple qu’un lecteur réseau est disponible sans affectation. Les autres pages consultent périodiquement cet inventaire. **Audio → Détecter** concerne uniquement les sorties Windows.
4. Si le relais est actif, arrêtez-le avant d’enregistrer. Cliquez sur **Ajouter une pièce** ou [importez les noms de Home Assistant](#importer-les-pièces-de-home-assistant). Saisissez un nom distinct, par exemple « Bureau » ou « Chambre 2 ». Choisissez un lecteur et le plafond de la pièce, puis cliquez sur **Enregistrer les pièces**.
5. Pour renommer une pièce, modifiez son nom dans la ligne. Le bouton **−** retire la ligne. **Annuler les modifications** restaure les choix enregistrés. La suppression d’une pièce conserve l’enceinte dans Music Assistant. Après suppression de la dernière pièce, affectez de nouveau un lecteur avant de démarrer le relais.
6. Passez à [Commandes Alexa](#commandes-alexa) pour mettre à jour les noms reconnus, puis redémarrez le relais.

![Trois pièces et une nouvelle enceinte disponible pour la terrasse](docs/pieces.png)

Vous pouvez créer des pièces sans nombre prédéfini. Chaque pièce nécessite un lecteur distinct. Le PC ne peut servir que dans une pièce. Les noms comportent de 1 à 48 caractères, dont au moins une lettre. Les lettres latines, chiffres, espaces, apostrophes et tirets sont acceptés. Deux noms qui ne diffèrent que par la casse ou les accents ne sont pas distingués.

**Volume** — Le plafond initial est de **5 %**. Cette version locale permet de choisir un plafond de **1 à 100 %** pour chaque sortie autorisée dans le profil. Une autre sortie reste limitée à 5 % sur le PC ou à 15 % sur le réseau, sauf autorisation antérieure à 20 %. L’autorisation du PC ne se transmet pas à une nouvelle sortie audio. Enregistrer un plafond ne change pas le niveau actuel. La lecture est bloquée si le niveau du lecteur dépasse le plafond ou reste inconnu. Vérifiez aussi le volume Windows et les commandes physiques. Le volume se règle pièce par pièce.

Si le profil exige une pièce explicite, précisez la pièce dans chaque demande vocale. Une commande sans lieu entraîne une demande de précision, même après une première commande réussie.

Vous pouvez donner la pièce séparément. Dites « Bureau », attendez la question et répondez « Joue La Bohème » ou « L’artiste Charles Aznavour ». Le nom de la pièce seul ne doit pas interrompre la lecture. La sélection vaut pour la réponse qui suit. Après une mise à jour, resynchronisez les commandes Alexa pour installer ce dialogue dans le brouillon français.

Une paire stéréo doit être reconnue comme un seul lecteur. Les autres lecteurs Sendspin et les appareils sans identité ou volume vérifiables ne sont pas sélectionnables. Une enceinte éteinte peut conserver son affectation inchangée. Un changement d’identité ou une sortie indisponible ne redirige jamais la musique vers une autre pièce.

## Importer les pièces de Home Assistant

Cette opération lit les noms des [pièces de Home Assistant](https://www.home-assistant.io/template-functions/areas/). Vous sélectionnez les noms à reprendre et associez vous-même les lecteurs. Les pièces de Home Assistant restent inchangées.

### Sans jeton

1. Dans **Pièces → Importer de Home Assistant**, laissez **Sans jeton** sélectionné. Cliquez sur **Copier le modèle**, puis **Ouvrir Home Assistant**.
2. Ouvrez **Outils de développement → Modèle** dans Home Assistant. Selon la version, les outils se trouvent dans **Paramètres → Outils**. Collez le modèle dans l’éditeur. Le résultat attendu ressemble à `["Bureau", "Chambre", "Terrasse"]`.
3. Copiez le résultat dans Studio Maison. Cliquez sur **Aperçu des pièces**, cochez les noms souhaités et sélectionnez **Ajouter la sélection**.
4. Complétez les lecteurs manquants et cliquez sur **Enregistrer les pièces**. Vous pouvez modifier les noms proposés avant de les enregistrer.

<details>
<summary>Voir le modèle et la fenêtre d’import</summary>

~~~jinja
{{ areas() | map('area_name') | list | to_json }}
~~~

![Import local de noms de pièces depuis le modèle Home Assistant](docs/import-ha.png)

</details>

### Avec un jeton ponctuel

Si vous préférez l’import direct, utilisez **Avec jeton** sur un réseau domestique de confiance. Vérifiez l’adresse privée et le port **80** ou **8123** du serveur associé. Créez un jeton d’accès longue durée dans **Profil → Sécurité** du compte administrateur Home Assistant et collez-le dans le champ masqué. Confirmez la destination puis cliquez sur **Aperçu des pièces**. Sélectionnez les noms comme ci-dessus.

L’application envoie le jeton à l’[API Home Assistant](https://developers.home-assistant.io/docs/api/rest/) de ce serveur en HTTP local, sans chiffrement du transport. Elle ne le conserve pas. Révoquez le jeton dédié après l’import. En cas de doute sur le réseau, utilisez la méthode sans jeton.

## Commandes Alexa

**Installer la skill** à l’étape 4 prépare le brouillon de base. La synchronisation ci-dessous compile les commandes pour les pièces et les raccourcis choisis. Faites-la à la première installation puis à chaque modification des noms ou des raccourcis. Le mode conversation et l’association d’un Echo se règlent sans recompiler le modèle.

1. Enregistrez les modifications de **Pièces**, puis ouvrez **Commandes Alexa**. Arrêtez le relais s’il est actif.
2. Cochez uniquement les pièces à commander à la voix. Vérifiez les phrases proposées et cliquez sur **Synchroniser la sélection**. Confirmez l’envoi à Amazon des noms cochés, des phrases des raccourcis correspondants et du modèle français.
3. Attendez la confirmation de compilation. Un brouillon tiers ou personnalisé n’est pas écrasé. Si la compilation échoue, consultez **Build History**, corrigez le nom si nécessaire, puis recommencez.
4. Cliquez sur **Démarrer le relais**. Dans la [console Amazon](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Saisissez « ouvre studio maison », puis une phrase affichée, par exemple « joue au bureau le titre get lucky » ou « joue sur la terrasse le titre la bohème ».

![Sélection des pièces et exemples de commandes françaises avant synchronisation](docs/commandes-alexa.png)

Vous pouvez choisir **jusqu’à 20 pièces vocales**. Les autres restent accessibles dans le lecteur Windows. Chaque nom doit être distinct à l’oral. Le modèle associe aux pièces les recherches, les commandes de lecture et les réglages disponibles. Les contrôles partagés limitent le nombre d’intentions nécessaires. La version de développement reste privée.

## Gestion Alexa

Cliquez sur **Vérifier Alexa** pour examiner les six points de l’installation, même pendant le fonctionnement du relais. Le diagnostic vérifie le profil ASK, l’organisation développeur, le brouillon, sa destination, le modèle français et l’activation des tests. Il ne lance aucune musique.

![Vérification du compte, du brouillon et des autorisations Alexa](docs/gestion-alexa.png)

- **Réparer la skill** — Arrêtez le relais, rétablissez la destination précédente si demandé, puis lancez la réparation. Elle vérifie la skill reconnue, reprend la compilation du modèle du foyer et réactive les tests. Un homonyme, une destination étrangère ou un modèle personnalisé inconnu bloque les modifications. Utilisez ensuite **Démarrer le relais**.
- **Désactiver la skill** — Arrêtez le relais et confirmez la désactivation. L’application coupe la liaison de la skill de développement avec le relais. Amazon conserve le brouillon. Les comptes, réglages audio et pièces sont préservés. Au prochain lancement, le lecteur et les scripts Home Assistant peuvent fonctionner localement sans ouvrir le tunnel de la skill. Pour rétablir la commande vocale, arrêtez le relais et utilisez **Réparer la skill**.
- **Retirer le reste de l’intégration** — Les scripts, l’exposition à Alexa et les routines sont indépendants. Retirez les éléments voulus dans [Alexa Smart Home](#alexa-smart-home) et dans l’application Alexa. Désactivez le démarrage Windows si vous ne voulez plus lancer le service.

## Tester la reconnaissance

1. Dans **Commandes Alexa**, cliquez sur **Tester les phrases**. Le test vérifie que le modèle du foyer correspond à celui compilé par Amazon. Le relais peut rester connecté.
2. L’application interroge le [profileur Amazon](https://developer.amazon.com/en-US/docs/alexa/smapi/utterance-profiler-api.html) avec **18 phrases écrites** pour la première pièce, un exemple par autre pièce synchronisée, chaque raccourci synchronisé et le nom de chaque pièce prononcé seul. Avec trois pièces sans raccourci, cela représente 23 tests. Elle compare l’action, la pièce et le paramètre attendus. Aucune commande audio n’est envoyée.
3. En cas d’écart, consultez **Voir les écarts** et les variantes proposées. **Interrompre** laisse se terminer la requête en cours. **Voir les exemples** affiche les commandes adaptées au foyer.
4. Pour un essai réel, ouvrez **Test → Alexa Simulator** dans la console Amazon ou essayez un Echo. Vérifiez le niveau des enceintes avant d’envoyer une commande de lecture.

![Aperçu de quatre résultats fictifs du test de reconnaissance](docs/test-vocal.png)

Le test de reconnaissance est distinct de **Diagnostic → Tester le foyer**, qui vérifie les services et les lecteurs. Une phrase comprise à l’écrit peut être transcrite différemment par un microphone.

## Conversation

Pour éviter de répéter « demande à Studio Maison », dites **« Alexa, Studio Maison »**, attendez la réponse et prononcez votre commande. Cette [forme courte d’ouverture](https://developer.amazon.com/en-US/docs/alexa/custom-skills/understanding-how-users-invoke-custom-skills.html) fonctionne dans le simulateur français.

1. Dans **Conversation**, activez **Enchaîner les commandes**. Dites par exemple « nom du morceau » si vous avez créé ce raccourci, puis « quel est le titre en cours » pendant qu’Alexa écoute encore. Pour terminer, dites « stop ». Pour arrêter la lecture, dites « arrête la musique au salon ».
2. Choisissez **Inchangé**, **Pause** ou **Atténuer**. En mode atténuation, définissez la réduction progressive entre 20 et 100 % du volume du lecteur. Sur un niveau déjà très faible, les paliers entiers du lecteur peuvent amener le son à zéro.
3. Cochez les pièces concernées. Avec un Echo associé, seule sa pièce peut être interrompue, si elle est cochée. Un Echo non associé peut interrompre les pièces cochées.
4. Activez **Reprise automatique** pour rétablir la lecture ou le niveau initial. Choisissez un délai de **0 à 10 secondes**, puis **Enregistrer les réglages**. Pour commencer, essayez **Pause**, votre pièce principale et **2 secondes**. Si la reprise est désactivée, le lecteur reste en pause ou au niveau réduit.

![Réglages de conversation, d’atténuation et d’association d’un Echo fictif](docs/conversation.png)

La [fenêtre d’écoute d’Alexa](https://developer.amazon.com/en-US/docs/alexa/custom-skills/manage-skill-session-and-session-attributes.html) ne dure que quelques secondes. Après une interruption prolongée, rouvrez Studio Maison. Le réglage ne transforme pas l’Echo en microphone permanent pour la skill.

**Quand la musique réagit-elle ?** Le relais reçoit l’ouverture de Studio Maison après reconnaissance par Alexa. Une demande directe en une phrase ou une routine peut arriver sans cette ouverture. Une question météo ne lance pas Studio Maison. Pour détecter le mot de réveil indépendamment de la skill, consultez [Écoute locale](#écoute-locale).

**Quand reprend-elle ?** Le délai démarre quand la conversation se termine, et non au dernier son émis par l’Echo. Si la notification de fin manque, le relais utilise un délai de secours de 18 secondes sans nouvelle demande, puis applique la durée choisie. Les temps de traitement du réseau et du lecteur s’ajoutent au délai. Les vérifications automatiques du relais chez Amazon ne déclenchent pas de pause.

Le relais intervient seulement sur une piste Qobuz active et vérifiable, sur un lecteur individuel. Il ne relance pas une musique déjà en pause à l’ouverture. Il vérifie encore le foyer, le lecteur, la file, la piste, la position en pause et le volume avant le retour. Une commande volontaire de pause ou d’arrêt dans Studio Maison annule la reprise. Si une autre application renvoie « pause » à une piste déjà en pause sans changer son état, Music Assistant peut ne pas signaler ce geste. En cas de doute, dites « arrête la musique » dans Studio Maison. Pendant une pause automatique, reprenez la lecture avant de demander un transfert.

## Associer un Echo

L’association sert à dire « suivant » ou « mets en pause » dans la bonne pièce, même si un autre Echo a commandé le foyer juste avant.

1. Synchronisez les pièces vocales et vérifiez que le relais 1.5 est en ligne.
2. Dans **Conversation → Echo et pièces**, cliquez sur **Détecter un Echo**.
3. Dans les 90 secondes, dites **« Alexa, Studio Maison »** sur l’appareil à associer. Évitez les autres Echo et le simulateur pendant cette opération. Si deux appareils répondent, relancez la détection.
4. Lorsque l’application indique qu’un appareil a répondu, donnez-lui un nom local, choisissez sa pièce et cliquez sur **Associer cet Echo**.
5. Pour changer de pièce, utilisez **Retirer**, puis recommencez. Réassociez aussi un appareil marqué **À réassocier**.

Le nom prononcé dans une commande est prioritaire. Sans nom, un Echo connu utilise sa pièce. Sinon, le relais garde la logique de la dernière pièce utilisée ou de la pièce unique. L’application ne récupère pas une liste des Echo de votre compte. Elle reconnaît l’appareil à partir d’une empreinte rattachée au compte et à la skill. Le nom de l’Echo reste dans le profil Windows.

## Raccourcis

Un raccourci associe une formule courte à une commande et une pièce fixes. Par exemple, « ambiance jazz » peut lancer la playlist Jazz dans le salon, ou « pause café » mettre en pause la cuisine.

1. Arrêtez le relais, ouvrez **Raccourcis → Nouveau raccourci**, puis entrez une phrase distincte des commandes existantes. Écrivez les nombres en lettres. Le foyer peut enregistrer jusqu’à 50 raccourcis.
2. Choisissez la pièce, l’action et, si nécessaire, le titre, le niveau ou la durée. Cliquez sur **Enregistrer**.
3. Choisissez **Synchroniser Alexa**, cochez les pièces concernées et cliquez sur **Synchroniser la sélection**. Les formulations des raccourcis choisis font partie du modèle transmis à Amazon. Leurs paramètres d’exécution restent dans le profil du foyer.
4. Redémarrez le relais, puis lancez **Tester les phrases**. Dites « Alexa, Studio Maison » puis le raccourci. Vous pouvez aussi dire « Alexa, dis à Studio Maison nom du morceau » si vous avez associé cette phrase à l’information sur le titre en cours.

![Liste des raccourcis, état de synchronisation et création d’une routine](docs/raccourcis.png)

## Alexa Smart Home

Pour une commande fixe comme « Alexa, active Pause musique salon », vous pouvez exposer un script Home Assistant à Alexa. La [connexion Smart Home](https://www.home-assistant.io/integrations/alexa.smart_home/#script) est distincte de la skill Studio Maison. Pour une recherche libre comme « joue le titre … », continuez à ouvrir Studio Maison.

### Accès local

1. Terminez l’association du serveur et des pièces. Ouvrez **Alexa Smart Home → Accès** sur le PC du foyer.
2. Cliquez sur **Sécurité du profil**. Dans le profil administrateur Home Assistant, créez un jeton longue durée dédié à Studio Maison. Le jeton utilisé pour [l’import ponctuel des pièces](#avec-un-jeton-ponctuel) ne suffit pas pour l’écoute continue.
3. Vérifiez le serveur et son port **80** ou **8123**. Collez le jeton uniquement dans le champ masqué de Studio Maison, lisez et cochez l’autorisation puis cliquez sur **Associer Home Assistant**. N’envoyez jamais ce jeton dans un message, une capture ou Git.

**Accès administrateur** — Le jeton reste protégé par Windows dans le profil du foyer pour les redémarrages. Les échanges HTTP et WebSocket locaux ne sont pas chiffrés. Utilisez seulement un réseau privé de confiance. Studio Maison vérifie le serveur Music Assistant associé avant d’envoyer le jeton. L’écoute est sortante vers Home Assistant. Ne publiez pas son API ni celle de Music Assistant dans le tunnel de la skill.

### Choisir et synchroniser les scripts

Ouvrez **Scripts → Actualiser l’aperçu**. Pour chaque pièce, Studio Maison propose pause, reprise, titre suivant, titre précédent, arrêt, coupure et rétablissement du son. Les raccourcis locaux utilisables comme actions fixes s’ajoutent à cette liste. À action et paramètre identiques, le premier raccourci donne son nom au script. Un script ne peut pas annoncer le titre en cours. Utilisez Studio Maison pour cette question.

![Sélection des scripts du foyer, état des éléments conformes et commandes à créer](docs/smart-home.png)

1. Cochez uniquement les scripts souhaités. Pour un premier essai, choisissez une pause. Examinez les lignes **À créer**, **Conforme** et les éventuels conflits.
2. Cliquez sur **Synchroniser la sélection**, vérifiez les noms et confirmez. L’application enregistre les scripts dans Home Assistant et les relit. Le script émet un événement local que le relais 1.5 associe à une commande vérifiée. Le lecteur, la source Qobuz et le plafond sont contrôlés au moment de l’exécution.
3. Laissez le relais 1.5 en marche. Attendez **Écoute des scripts active**. Dans **Voir les scripts**, exécutez la pause avec un lecteur déjà au repos pour vérifier le trajet, puis faites un essai à faible volume pendant une lecture.
4. Si vous modifiez une pièce ou un raccourci, actualisez l’aperçu et resynchronisez. Faites cette opération séparément de la synchronisation du modèle vocal. Évitez les modifications simultanées dans un autre éditeur. Un script de même nom ou modifié en dehors de Studio Maison est préservé.

### Relier les scripts à Alexa

Dans **Liaison Alexa**, suivez les étapes du [guide Nabu Casa](https://support.nabucasa.com/hc/en-us/articles/25619363899677-Configuring-Amazon-Alexa-to-work-with-Home-Assistant). Une liaison Home Assistant déjà opérationnelle peut être réutilisée. Le parcours Home Assistant Link, anciennement Home Assistant Cloud, peut demander un abonnement. L’EXE ne souscrit aucun service payant.

1. Connectez le compte Nabu Casa du foyer si nécessaire. Dans **Paramètres → Assistants vocaux → Alexa → Exposer**, sélectionnez uniquement les scripts choisis.
2. Sur le téléphone, dans **Alexa → Skills et jeux**, activez [Home Assistant Smart Home](https://www.amazon.fr/Home-Assistant/dp/B0772J1QKB) et validez l’association des comptes. Dites « Alexa, détecte mes appareils ».
3. Reprenez le nom affiché dans l’aperçu. Pour un script nommé « Pause musique », essayez « Alexa, active Pause musique ». Le mot « active » peut aider Alexa à distinguer le script d’une commande multimédia intégrée.

![Trois étapes pour relier Home Assistant et exposer les scripts à Alexa](docs/liaison-alexa.png)

L’état **Écoute des scripts active** confirme la liaison locale avec le PC. Vérifiez séparément que le script a été découvert côté Amazon et que la bonne pièce répond sur votre Echo.

### Réparer ou retirer les scripts

- **Vérifier et réparer** analyse les éléments gérés manquants ou à mettre à jour. Examinez la sélection avant confirmation. La réparation ne supprime pas de script.
- Dans **Entretien**, utilisez **Retirer la sélection** avant de dissocier le compte. Seuls les scripts gérés et reconnus sont admissibles. Vérifiez ensuite les appareils et scènes exposés dans Alexa.
- **Oublier l’accès** retire le jeton et le registre local de ce PC. Les éventuels scripts restants dans Home Assistant ne peuvent plus commander Studio Maison. Révoquez le jeton dédié dans **Profil → Sécurité**. Si vous changez de PC, de serveur ou de compte, procédez à ce nettoyage avant de transférer l’installation.

## Routines personnelles

Amazon a [retiré Alexa Routines Kit le 13 mai 2026](https://developer.amazon.com/en-US/docs/alexa/ask-overviews/deprecated-features.html). La création d’une routine personnelle et son activation se font dans l’application Alexa. L’assistant de Studio Maison prépare chaque formule et conserve vos confirmations sur ce PC.

1. Dans **Raccourcis → Préparer une routine**, choisissez un raccourci synchronisé. Vérifiez le déclencheur, par exemple « ambiance jazz ». La liste signale les doublons déjà suivis sur ce PC. Vérifiez aussi vos anciennes routines sur le téléphone.
2. Cliquez sur **Préparer l’action** et copiez la phrase proposée. Dans **Alexa → Plus → Routines → +**, créez un déclencheur vocal puis une [action personnalisée](https://digprjsurvey.amazon.com/csad/help/node/GLXY7RFX3L5GH2VR). Collez ou recopiez la commande sans le mot Alexa et testez-la avant d’enregistrer.
3. Dans Studio Maison, cliquez sur **Vérifier la routine**. Une fois la routine enregistrée et testée sur votre Echo, cochez la confirmation, puis **Marquer comme configurée**. Passez au raccourci suivant si nécessaire.

![Première étape de préparation d’une routine personnelle](docs/routine.png)

Le bouton **Retirer le suivi** efface seulement votre confirmation locale. Supprimez ou corrigez la routine dans Alexa. Les actions personnalisées dépendent du compte, de la région et de la compatibilité avec la skill en développement. Si cette méthode ne fonctionne pas, utilisez **Alexa Smart Home** ou le mode **Conversation**.

## Écoute locale

**Cette option utilise le microphone du PC.** Une skill ne reçoit pas de notification générale quand un Echo entend son mot de réveil. Ce mode est indépendant de l’Echo et peut réagir à une voix dans la pièce, à la télévision ou à un enregistrement. Il ne connaît pas la fin de la réponse d’Alexa.

1. Choisissez **Pause** ou **Atténuer** dans **Conversation**, cochez la pièce du PC et enregistrez. Laissez le relais actif.
2. Ouvrez **Écoute locale**. Choisissez la pièce du microphone et une durée de **3 à 20 secondes**. La valeur initiale est de 8 secondes. Le délai de reprise configuré s’y ajoute. Si une session Studio Maison prend le relais entre-temps dans cette pièce, la fin de conversation détermine le retour.
3. Cochez l’autorisation pour cette session seulement, cliquez sur **Activer le micro** et confirmez. L’application utilise le moteur vocal Windows installé en français de France ou, à défaut, en anglais américain. En l’absence de moteur compatible, installez un composant vocal Windows pris en charge.
4. Pour arrêter, cliquez sur **Micro actif · Couper** dans la barre latérale ou appuyez sur **Échap**. Réduire ou fermer la fenêtre arrête également le microphone. Il reste coupé au prochain lancement.

![Détection facultative du mot Alexa avec le microphone du PC, inactif au départ](docs/ecoute-locale.png)

Le [moteur vocal local de Windows](https://learn.microsoft.com/en-us/dotnet/api/system.speech.recognition.speechrecognitionengine?view=netframework-4.8.1) traite le signal. Studio Maison ne sauvegarde ni audio ni transcription et communique seulement la pièce et la durée au relais local. Ce choix n’affecte pas la façon dont l’Echo traite vos demandes chez Amazon.

## Commandes de lecture

Dites **« Alexa, Studio Maison »**, puis une des phrases ci-dessous. Avec **Enchaîner les commandes**, parlez à nouveau pendant la courte fenêtre d’écoute. Sinon, rouvrez la skill ou formulez la demande complète, par exemple « Alexa, demande à Studio Maison de couper le son au salon ».

| Exemple après ouverture de la skill | Résultat |
| --- | --- |
| « Mets du Daft Punk au salon » | Recherche l’artiste dans Qobuz. |
| « Joue Get Lucky au salon » | Cherche d’abord un titre correspondant. Pour éviter une ambiguïté, précisez « joue au salon le titre Get Lucky ». |
| « Joue au salon l’album Random Access Memories » | Remplace la file de la pièce par l’album choisi. |
| « Mets la playlist jazz au salon » | Cherche une playlist Qobuz. |
| « Mets en pause dans le salon » puis « relance la musique au salon » | Met en pause, puis reprend une file déjà en pause. |
| « Suivant » ou « précédent » | Change de titre dans la dernière pièce utilisée à la voix. |
| « Moins fort au salon » ou « règle le volume du salon à quatre pour cent » | Baisse ou fixe le niveau du lecteur dans la limite de la pièce. |
| « Coupe le son au salon » puis « remets le son au salon » | Utilise la sourdine du lecteur si elle est disponible. La lecture peut continuer en silence. |
| « Stop au salon » ou « arrête la musique au salon » | Arrête la lecture. **« Stop » seul ferme le dialogue** et laisse la musique en cours. |
| « Quel est le titre en cours au salon » | Annonce le titre et l’artiste disponibles pour la piste Qobuz en lecture ou en pause. |
| « Active la lecture aléatoire au salon » | Mélange la file. Dites « désactive la lecture aléatoire au salon » pour revenir à l’ordre normal. |
| « Répète ce titre au salon » ou « répète la file au salon » | Répète le titre ou la file entière. Pour répéter un album, lancez-le seul dans la file. « Désactive la répétition au salon » arrête la boucle. |
| « Ajoute au salon le titre Get Lucky » | Ajoute un titre à la fin de la file sans lancer la lecture. |
| « Ajoute ce titre à mes favoris au salon » | Ajoute la piste courante aux favoris de Music Assistant. Selon vos réglages, cet ajout peut aussi être synchronisé avec Qobuz. |
| « Arrête la musique dans dix minutes au salon » | Programme un arrêt. « Annule la minuterie au salon » l’annule. |
| « Transfère la musique du salon vers la cuisine » | Déplace la file Qobuz du salon vers la cuisine et remplace l’ancienne file de la cuisine. |
| « Joue partout le titre Get Lucky » ou « arrête la musique partout » | Vise les pièces synchronisées avec Alexa. Le réglage du volume reste individuel. |

**Dernière pièce** — Avec une seule pièce vocale, les commandes sans lieu la ciblent. Avec plusieurs pièces et sans Echo associé, indiquez d’abord le nom d’une pièce. Le relais conserve la dernière commande individuelle réussie dans le profil Windows du foyer. Après un transfert, il retient la destination. Si la pièce a été retirée ou réaffectée, précisez de nouveau le nom.

**Depuis le PC** — Sélectionnez une seule pièce dans **Lecteur Qobuz → Options de lecture**. Pour ajouter un morceau précis à la file, cherchez un titre et cliquez sur **Ajouter à la file** à côté du résultat. Les options de la pièce comprennent la répétition, la lecture aléatoire, la sourdine, les détails du titre, les favoris, le transfert et la minuterie.

![Options de lecture individuelles et minuterie dans le lecteur Windows](docs/options-lecture.png)

- **Sourdine** — Sans sourdine native, l’application peut réduire le niveau à zéro si la commande directe du volume est disponible. Rétablissez alors un niveau précis et faible. Aucun ancien volume inconnu n’est restauré.
- **Minuterie** — Le relais automatique doit rester actif. Programmez de 1 à 180 minutes pendant la lecture de Qobuz. Une nouvelle minuterie remplace la précédente pour cette pièce. À l’échéance, le relais revérifie l’identité, la source et la lecture. Une piste en pause, un groupe ou une autre source ne sont pas arrêtés. Après plus d’une minute d’indisponibilité, l’arrêt expire.
- **Transfert** — Allumez les deux appareils et utilisez des lecteurs indépendants. La musique quitte la pièce de départ. Sa file Qobuz remplace celle de destination, y compris si elle est en pause. Le profil local peut autoriser ce remplacement même pendant une autre lecture. La destination conserve son propre volume. Évitez les commandes simultanées. Le pilote vérifie les deux plafonds et refuse les files de départ mixtes, dynamiques ou non vérifiables.

## Diffusion dans plusieurs pièces

Dans **Lecteur Qobuz**, sélectionnez une pièce principale. Cliquez sur **Plusieurs pièces** puis cochez les autres destinations, ou utilisez **Toutes les pièces**. **Une seule pièce** ramène la sélection à la pièce principale. Sélectionner une pièce supplémentaire ne lance aucune musique. Recherchez un titre et cliquez sur **Écouter** pour remplacer les files concernées.

![Lecteur Qobuz avec trois destinations sélectionnées et l’option de file commune](docs/multiroom.png)

| Mode | Fonctionnement |
| --- | --- |
| Flux indépendants | Studio Maison vérifie les lecteurs et leurs plafonds, puis demande presque en même temps le même résultat Qobuz à chaque file. Les enceintes peuvent être décalées. La file affichée et le volume correspondent à la pièce principale. |
| **File commune Music Assistant** | Une seule file diffuse le titre sur les membres d’un groupe permanent compatible. Ce mode convient notamment quand les flux indépendants sont limités par le compte. La synchronisation dépend des protocoles et des appareils. |

Pour la file commune, créez dans **Music Assistant → Paramètres → Lecteurs → Ajouter un lecteur de groupe** un [groupe permanent](https://www.music-assistant.io/faq/groups/) avec les lecteurs souhaités. Désactivez **Let speakers join and leave** pour fixer les membres et allumez chaque enceinte. Dans Studio Maison, sélectionnez **exactement les mêmes pièces** puis cochez **File commune Music Assistant**. Le groupe doit être unique, sans groupe imbriqué, et ses réglages lisibles par le compte associé. Chaque lecteur conserve son plafond. Il n’y a pas de volume collectif.

Un groupe temporaire, dynamique ou différent de votre sélection est refusé. L’application ne bascule pas silencieusement sur des flux indépendants. Avant le premier essai, réglez les volumes individuellement dans Music Assistant. En cas d’envoi partiel, vérifiez les pièces indiquées avant de recommencer. Un arrêt ou une pause sur des files indépendantes reste possible sur les sorties joignables.

À la voix, **« partout »** utilise les pièces synchronisées avec Alexa. Si un groupe permanent correspond exactement à ces lecteurs, la commande utilise sa file commune après vérification. Sinon, le relais demande des lectures indépendantes. Pour choisir un sous-ensemble de pièces, utilisez le lecteur Windows. Changer la sélection ne déplace pas la musique. **Transférer** déplace la file d’une pièce à une autre.

<details>
<summary>Voir le lecteur avec une seule pièce sélectionnée</summary>

![Lecteur Qobuz avec choix de la pièce principale et recherche](docs/lecteur.png)

</details>

## Tunnel Alexa

Les demandes signées d’Amazon transitent par Cloudflare jusqu’au relais de ce PC. Les identifiants Qobuz restent dans Music Assistant. Un seul PC doit gérer la destination d’une skill.

| Mode | Usage |
| --- | --- |
| [Tunnel temporaire](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) | Actif par défaut. Aucune configuration Cloudflare. Après une coupure, la nouvelle adresse peut demander plusieurs minutes à Amazon. |
| Tunnel nommé | Adresse stable avec un domaine géré par Cloudflare et un jeton de tunnel dédié au foyer. L’application réutilise la même URL après une coupure ou un redémarrage de Windows. |

### Configurer une adresse fixe

1. Dans **Tunnel Alexa**, arrêtez le relais s’il est actif. Ouvrez [Cloudflare](https://dash.cloudflare.com/). Dans **Networking → Tunnels**, créez un tunnel dédié au foyer et choisissez un sous-domaine libre, par exemple `alexa.example.org`. Suivez [les instructions Cloudflare](https://developers.cloudflare.com/tunnel/get-started/) pour préparer le domaine.
2. Copiez [le jeton du tunnel](https://developers.cloudflare.com/tunnel/reference/tunnel-tokens/) uniquement. Si Cloudflare affiche une commande d’installation, ne prenez que la valeur du jeton. L’EXE contient déjà le connecteur. Ne lancez aucun service Cloudflare supplémentaire avec ce jeton.
3. Dans **Routes → Add route → Published application**, indiquez le sous-domaine choisi, laissez le chemin vide et définissez le service **HTTP** avec pour destination `127.0.0.1:17831`. L’URL complète est **`http://127.0.0.1:17831`**. Publiez uniquement ce relais. Ne créez aucune route vers Home Assistant ou Music Assistant.
4. Dans Studio Maison, saisissez le nom d’hôte seul et collez le jeton dans le champ masqué. Cliquez sur **Enregistrer l’adresse fixe**, puis **Démarrage et test → Démarrer le relais**. Si Cloudflare attend la connexion du tunnel avant d’afficher les routes, faites cette étape avant de terminer l’étape 3.
5. Attendez la confirmation du simulateur Amazon. Le premier changement d’adresse peut prendre plusieurs minutes. Ensuite, le redémarrage automatique garde la même destination. La VM, le réseau, Cloudflare et Alexa ont toujours besoin de démarrer et de répondre.

![Configuration du tunnel et URL locale du relais Alexa](docs/tunnel.png)

Le jeton est conservé dans le profil protégé de l’utilisateur Windows. Ne le partagez pas dans une capture, un message ou un dépôt Git. Pour le renouveler, arrêtez le relais et enregistrez le nouveau jeton. **Revenir au tunnel temporaire** retire la configuration fixe du PC. Le tunnel et son DNS restent dans le compte Cloudflare.

**Arrêter le relais** rétablit volontairement le service précédent de la skill. Au lancement suivant, Amazon peut donc redemander un délai de propagation. Pour préserver la destination fixe au quotidien, laissez le relais fonctionner et fermez simplement la fenêtre.

## Vérifications finales

Le test silencieux démarre à la dernière étape dès la confirmation d’Amazon. Si le relais attend toujours sa connexion après environ une minute, l’assistant affiche un premier bilan puis le renouvelle après confirmation. Relancez-le à tout moment avec **Diagnostic → Tester le foyer**.

![Exemple de bilan dans Diagnostic avec trois pièces fictives](docs/bilan.png)

Le bilan contrôle l’identité du serveur, l’accès au catalogue Qobuz, les lecteurs affectés, leur niveau et le démarrage Windows de cette copie. Pour Alexa, il utilise le résultat du dernier essai d’ouverture du simulateur sur la connexion active. Il ne modifie ni le volume ni les files d’attente.

- [ ] Dans **Lecteur Qobuz**, choisissez une première pièce. Lancez un morceau à faible volume, vérifiez la provenance du son, puis essayez la pause, la reprise et le titre suivant.
- [ ] Testez chaque autre pièce séparément. Si vous utilisez la sélection multiple, vérifiez que seules les enceintes choisies diffusent le morceau.
- [ ] Dans **Console Alexa → Test → Alexa Simulator**, saisissez « ouvre studio maison ». Attendez « Studio Maison est prêt », puis saisissez une des phrases de **Commandes Alexa**. Vérifiez le son. Le profileur de l’onglet Build ne diffuse aucune musique.
- [ ] Si vous avez une pièce nommée Salon, essayez « demande à studio maison de mettre la musique en pause au salon ». « Stop » seul ferme le dialogue.
- [ ] À la prochaine ouverture de session Windows, contrôlez la connexion et relancez un titre sans ouvrir le lecteur Web.

Les captures montrent un foyer fictif. La version 1.5 a retrouvé une skill existante et validé ses six contrôles en lecture seule. La création d’un script de pause et la réception de sa commande ont été vérifiées sur un serveur Home Assistant réel avec un lecteur au repos. La création d’une nouvelle skill et les opérations de réparation et de retrait ont été testées en simulation. La liaison à un compte Alexa Smart Home, les routines du téléphone et les essais sur Echo et Phantom Ultimate restent à vérifier sur place.

## Réglages disponibles

| Besoin | Où intervenir |
| --- | --- |
| Nom du foyer, démarrage Windows, marche et arrêt du relais | **Réglages**. Fermer la fenêtre laisse le relais actif. |
| Changer les haut-parleurs du PC | **Réglages → Arrêter le relais → Modifier la sortie**. Associez la sortie, vérifiez les affectations dans **Pièces**, puis relancez le relais. |
| Affecter les lecteurs et régler les plafonds | **Pièces**. Créez les pièces voulues et choisissez une sortie par pièce. |
| Interrompre la musique ou associer un Echo | **Conversation**. Pour un réveil par le micro du PC, ouvrez **Écoute locale**. |
| Créer une phrase fixe | **Raccourcis**, puis **Commandes Alexa → Synchroniser la sélection**. |
| Vérifier ou désactiver la skill de développement | **Gestion Alexa**. |
| Créer et retirer des commandes fixes | **Alexa Smart Home → Scripts** ou **Entretien**. |
| Préparer une routine personnelle | **Raccourcis → Préparer une routine**. |
| Modifier les pièces reconnues à la voix | **Commandes Alexa → Synchroniser la sélection**. |
| Changer de serveur ou de skill | Arrêtez le relais. Utilisez **Serveur et comptes → Configurer** ou **Identifiant de la skill Alexa → Changer de skill**. Une nouvelle association serveur remplace les réglages locaux. |
| Compte et catalogue Qobuz, protocoles réseau | **Music Assistant**. La création de la paire stéréo dépend de l’application du fabricant. |
| Adresse fixe ou temporaire | **Tunnel Alexa**. Le domaine et le jeton se préparent dans le compte Cloudflare du foyer. |

<details>
<summary>Voir l’écran Réglages avec des données de démonstration</summary>

![Réglages du foyer, du relais, du démarrage, de la sortie et de la skill](docs/reglages.png)

</details>

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| **Installer le serveur** reste grisé | Cliquez sur **Vérifier le PC** et corrigez le problème indiqué. Si le relais est déjà en marche, arrêtez-le avant de modifier le serveur. |
| La VM est introuvable | Vérifiez VirtualBox, la carte réseau en pont et le réseau domestique. Si la VM démarre encore, patientez puis cliquez sur **Détecter la VM**. |
| **Associer le serveur** échoue | Vérifiez l’adresse, le Skill ID et la présence d’une seule source Qobuz disponible. Revenez aux étapes 3 et 4. |
| L’Echo n’est pas reconnu | Attendez la connexion du relais. Relancez la détection, puis ouvrez Studio Maison uniquement sur cet Echo. |
| La musique ne reprend pas | Vérifiez la reprise automatique, la source, la file individuelle et le volume. Une commande volontaire ou un changement de piste peut annuler la reprise. |
| Le micro ne réagit pas | Vérifiez le moteur vocal, le micro par défaut et les autorisations Windows. Laissez l’application ouverte et non réduite. Testez dans le calme. |
| Amazon refuse la création ou le compte est ambigu | Utilisez **Gestion Alexa → Vérifier Alexa**. Vérifiez le compte développeur, sa seule organisation et l’absence d’un autre brouillon Studio Maison. Si besoin, ouvrez **Configuration manuelle**. |
| Un script HA est en conflit | Vérifiez les noms déjà utilisés dans Home Assistant et l’état du script. N’écrasez pas une modification externe. |
| Le script est créé mais ne commande rien | Vérifiez que le relais 1.5 écoute les événements, que l’accès administrateur reste valide et que les horloges du PC et de la VM sont proches. Testez le script dans Home Assistant avant l’exposition à Alexa. |
| La lecture est refusée à cause du volume | Vérifiez le volume du lecteur de la pièce dans Music Assistant. Ramenez-le sous le plafond de la pièce avant de réessayer. Baisser uniquement le volume de Windows ne suffit pas. |
| Une enceinte manque | Vérifiez la liste des lecteurs dans Music Assistant, son protocole, son appairage et son volume. Dégroupez le lecteur et cliquez sur **Actualiser les lecteurs**. |
| **Tester les phrases** reste grisé | Vérifiez l’association du serveur. Arrêtez le relais et synchronisez la sélection depuis la version 1.3 avant de relancer le relais. |
| Le transfert est refusé | Vérifiez que la source lit des titres Qobuz et que les deux lecteurs sont allumés, indépendants et sans annonce en cours. Si le profil protège une lecture en cours à destination, mettez-la en pause. Aucun vidage manuel de file n’est nécessaire. |
| Le nom d’une pièce manque dans Alexa | Enregistrez les pièces, arrêtez le relais et vérifiez les cases cochées dans **Commandes Alexa**. Relancez la synchronisation, puis le relais. |
| Une seule enceinte joue | Vérifiez la sélection, la disponibilité des lecteurs et le nombre de flux autorisés. Essayez la [file commune](#diffusion-dans-plusieurs-pièces) si les enceintes le permettent. |
| Le tunnel nommé ne se connecte pas | Vérifiez le domaine, la route HTTP locale, le jeton et le port 17831. Le relais ne bascule pas sur une adresse aléatoire en cas d’erreur. |
| La restauration reste en attente | Utilisez **Réglages → Restaurer la destination Alexa** si le relais est arrêté et que vous souhaitez abandonner le point d’entrée précédent. |
| Le son sort au mauvais endroit ou reste muet | Vérifiez le lecteur, la sortie DirectSound associée, le volume Windows et le son de l’appareil. Après une longue pause, relancez un titre si le lecteur est au repos. |
| Alexa annonce « Launch Request » ou « Intent » | Vérifiez le mode Development, attendez la fin de la reconnexion, fermez le dialogue et rouvrez la skill. Consultez [le guide du relais](ALEXA-PC.md). |
| Le démarrage est géré par une autre copie | Désactivez-le depuis la copie d’origine avant de l’activer ici. Un seul PC doit gérer la destination d’une même skill. |

## Vérification et compilation pour le développement

Les commandes suivantes nécessitent le SDK .NET 10, Python 3.13 ou supérieur avec le lanceur Windows et npm. Ces outils de compilation ne sont pas requis chez les utilisateurs.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\verifier.ps1 -ComparerSources
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1 -TesterInterface
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\test-deploiement.ps1
~~~

Le build crée le fichier de distribution et son empreinte dans le dossier dist. Il assemble uniquement les fichiers autorisés et les dépendances épinglées. Le vérificateur utilise un profil temporaire isolé. L’option facultative **-VerifierFoyer** interroge aussi en lecture seule l’installation existante et effectue une recherche Qobuz. Les essais de création de VM, de première association et des commandes d’écriture restent distincts des vérifications sur un foyer déjà configuré.
