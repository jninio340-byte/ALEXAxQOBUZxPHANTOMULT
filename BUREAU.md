# Installer Studio Maison 1.2 sur un PC Windows

**[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.2.0/StudioMaison.exe)** · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.2.0/StudioMaison.exe.sha256) · [Version publiée](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/tag/v1.2.0)

**Écoutez Qobuz sur le PC, sur une enceinte réseau ou dans plusieurs pièces.** Studio Maison installe ses outils, accompagne la création du serveur et relie votre skill Alexa à Music Assistant. Vous validez vos comptes et choisissez où la musique doit sortir. Le navigateur peut ensuite être fermé.

| Votre objectif | Où aller |
| --- | --- |
| Mettre à jour la version 1.0 ou 1.1 | [Conserver le foyer existant](#mise-à-jour) |
| Préparer un nouveau PC | [Installation en six étapes](#première-installation) |
| Voir les enceintes Wi-Fi ou Ethernet | [Enceintes du foyer](#enceintes-du-foyer) |
| Utiliser une adresse Cloudflare fixe | [Tunnel Alexa](#tunnel-alexa) |
| Récupérer les noms de Home Assistant | [Importer les pièces](#importer-les-pièces-de-home-assistant) |
| Apprendre les noms de pièces à Alexa | [Commandes Alexa](#commandes-alexa) |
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

Comparez la valeur de **Hash** à la première chaîne du [fichier d’empreinte de la version 1.2.0](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.2.0/StudioMaison.exe.sha256), sans tenir compte des majuscules. Si elles diffèrent, ne lancez pas le fichier.

</details>

## Mise à jour

1. Dans la copie qui gère actuellement Alexa, arrêtez le relais et attendez son arrêt. Si vous passez des scripts du dépôt à l’EXE, désactivez aussi le démarrage automatique de la copie source. Ne lancez jamais deux relais pour la même skill.
2. Quittez Studio Maison et ouvrez le nouvel EXE depuis votre dossier de téléchargement, hors du dossier d’installation. L’EXE conserve la version précédente lors du remplacement et réutilise le profil Windows. La version 1.2 reprend les pièces et plafonds de la 1.1. Un ancien profil avec le lecteur du PC seul conserve le salon à 5 %.
3. Dans **Pièces**, vérifiez les lecteurs et ajoutez vos autres pièces. Si les noms ont changé, suivez [Commandes Alexa](#commandes-alexa) avant de relancer le relais. Dans **Réglages**, vérifiez le démarrage et terminez par **Diagnostic → Tester le foyer**.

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

1. Cliquez sur **Connexion Amazon**. Dans le navigateur, autorisez l’outil officiel ASK CLI avec le compte développeur du foyer. Revenez dans sa fenêtre, confirmez la connexion, puis répondez non à la proposition de lier AWS. Le mode PC n’exige pas de déploiement Lambda.
2. Choisissez **Retrouver ma skill**. Si elle existe, réutilisez la bonne skill. Sinon, cliquez sur **Créer une skill** et terminez sa création dans la [console Amazon](https://developer.amazon.com/alexa/console/ask).
3. Pour une nouvelle skill, choisissez **Studio Maison**, **French (FR)**, **Music & Audio**, **Custom**, **Provision your own**, puis **Start from Scratch**.
4. Revenez dans Studio Maison. Retrouvez la skill ou collez son **Skill ID**. Cliquez sur **Configurer et compiler** et attendez la confirmation. Vérifiez **Test → Development → French (FR)** dans la console.

L’import automatique protège les modèles personnalisés. En cas de refus, vérifiez le compte, la langue et le brouillon dans le [guide Alexa](ALEXA.md). Ne remplacez pas une autre skill du foyer. Pour cet usage personnel, laissez la skill en développement sans la publier sur le store.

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

1. Si vous avez personnalisé les noms de pièces, [synchronisez les commandes Alexa](#commandes-alexa). Pour une adresse fixe, suivez [Tunnel Alexa](#tunnel-alexa) avant de démarrer. Sans domaine, le tunnel temporaire fonctionne par défaut.
2. Cliquez sur **Activer** pour les prochaines ouvertures de session Windows, puis sur **Démarrer le relais** pour cette session. Confirmez la liaison de la skill de développement du foyer.
3. Restez sur **Démarrage** jusqu’au [test automatique](#vérifications-finales). Consultez le détail sous les boutons de démarrage.

Le PC doit rester allumé, connecté au réseau, avec la session Windows du foyer ouverte. Le démarrage ne lance aucun morceau. Vous pouvez fermer la fenêtre de Studio Maison et le navigateur.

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

**Volume** — Le plafond initial est de **5 %**. Vous pouvez choisir de **1 à 5 % sur le PC** et de **1 à 15 % sur une enceinte réseau**. Enregistrer un plafond ne change pas le niveau actuel. La lecture est bloquée si le niveau du lecteur dépasse le plafond ou reste inconnu. Vérifiez aussi le volume Windows et les commandes physiques. Le volume se règle pièce par pièce.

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

Les noms du salon et de la cuisine des anciens profils restent utilisables. Pour ajouter, renommer ou retirer une pièce dans la skill de développement, procédez ainsi.

1. Enregistrez les modifications de **Pièces**, puis ouvrez **Commandes Alexa**. Arrêtez le relais s’il est actif.
2. Cochez uniquement les pièces à commander à la voix. Vérifiez les phrases proposées et cliquez sur **Synchroniser la sélection**. Confirmez l’envoi à Amazon des noms cochés et du modèle français.
3. Attendez la confirmation de compilation. Un brouillon tiers ou personnalisé n’est pas écrasé. Si la compilation échoue, consultez **Build History**, corrigez le nom si nécessaire, puis recommencez.
4. Cliquez sur **Démarrer le relais**. Dans la [console Amazon](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Saisissez « ouvre studio maison », puis une phrase affichée, par exemple « joue au bureau le titre get lucky » ou « joue sur la terrasse le titre la bohème ».

![Sélection des pièces et exemples de commandes françaises avant synchronisation](docs/commandes-alexa.png)

Ce modèle gère **jusqu’à 20 pièces vocales**. Chaque pièce utilise 12 intentions et la skill en conserve 5 intégrées, soit 245 pour 20 pièces, dans la [limite de 250 intentions d’Amazon](https://www.developer.amazon.com/en-US/docs/alexa/custom-skills/create-the-interaction-model-for-your-skill.html). Les autres pièces restent disponibles sur le PC. Vous pouvez changer la sélection. Après une suppression ou un changement de nom, le relais refuse les anciennes destinations absentes du profil.

## Diffusion dans plusieurs pièces

Dans **Lecteur Qobuz**, sélectionnez une pièce principale. Cliquez sur **Plusieurs pièces** puis cochez les autres destinations, ou utilisez **Toutes les pièces**. **Une seule pièce** ramène la sélection à la pièce principale. Sélectionner une pièce supplémentaire ne lance aucune musique. Recherchez un titre et cliquez sur **Écouter** pour remplacer les files concernées.

![Lecteur Qobuz avec trois destinations sélectionnées et l’option de file commune](docs/multiroom.png)

| Mode | Fonctionnement |
| --- | --- |
| Flux indépendants | Studio Maison vérifie les lecteurs et leurs plafonds, puis demande presque en même temps le même résultat Qobuz à chaque file. Les enceintes peuvent être décalées. La file affichée et le volume correspondent à la pièce principale. |
| **File commune Music Assistant** | Une seule file diffuse le titre sur les membres d’un groupe permanent compatible. Ce mode convient notamment quand les flux indépendants sont limités par le compte. La synchronisation dépend des protocoles et des appareils. |

Pour la file commune, créez dans **Music Assistant → Paramètres → Lecteurs → Ajouter un lecteur de groupe** un [groupe permanent](https://www.music-assistant.io/faq/groups/) avec les lecteurs souhaités. Désactivez **Let speakers join and leave** pour fixer les membres et allumez chaque enceinte. Dans Studio Maison, sélectionnez **exactement les mêmes pièces** puis cochez **File commune Music Assistant**. Le groupe doit être unique, sans groupe imbriqué, et ses réglages lisibles par le compte associé. Chaque lecteur conserve son plafond. Il n’y a pas de volume collectif.

Un groupe temporaire, dynamique ou différent de votre sélection est refusé. L’application ne bascule pas silencieusement sur des flux indépendants. Avant le premier essai, réglez les volumes individuellement dans Music Assistant. En cas d’envoi partiel, vérifiez les pièces indiquées avant de recommencer. Un arrêt ou une pause sur des files indépendantes reste possible sur les sorties joignables.

Les commandes Alexa ciblent **une pièce nommée**. La sélection multiple est pilotée depuis le lecteur Windows. Changer de sélection ne déplace pas la musique en cours. Les transferts de file restent réservés au [pilote Lambda séparé](INSTALLATION.md).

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

Les captures montrent un foyer fictif. Le lecteur du PC, la recherche Qobuz, la reconnaissance du modèle historique et l’ouverture de la skill existante ont été contrôlés sur une installation réelle. L’import des pièces, la compilation du nouveau modèle et la diffusion multiple ont été testés avec des données simulées. Les essais sur un deuxième PC vierge, le routage sur un domaine Cloudflare réel, le microphone d’un Echo et les Phantom Ultimate restent à effectuer.

## Réglages disponibles

| Besoin | Où intervenir |
| --- | --- |
| Nom du foyer, démarrage Windows, marche et arrêt du relais | **Réglages**. Fermer la fenêtre laisse le relais actif. |
| Changer les haut-parleurs du PC | **Réglages → Arrêter le relais → Modifier la sortie**. Associez la sortie, vérifiez les affectations dans **Pièces**, puis relancez le relais. |
| Affecter les lecteurs et régler les plafonds | **Pièces**. Créez les pièces voulues et choisissez une sortie par pièce. |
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
| La lecture est refusée à cause du volume | Vérifiez le volume du lecteur de la pièce dans Music Assistant. Ramenez-le sous le plafond de la pièce avant de réessayer. Baisser uniquement le volume de Windows ne suffit pas. |
| Une enceinte manque | Vérifiez la liste des lecteurs dans Music Assistant, son protocole, son appairage et son volume. Dégroupez le lecteur et cliquez sur **Actualiser les lecteurs**. |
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
