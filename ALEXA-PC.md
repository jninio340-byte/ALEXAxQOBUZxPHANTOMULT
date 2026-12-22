# Commander Qobuz depuis la console Alexa

**Avec [Studio Maison 1.2 pour Windows](BUREAU.md)**, suivez **Installation**. L’EXE fournit les composants du relais et utilise la seule source Qobuz disponible dans Music Assistant. Saisissez votre mot de passe Qobuz uniquement dans Music Assistant. L’association du serveur dans l’EXE ne requiert pas de lecteur Web.

| Choix dans l’EXE | Fonctionnement du relais |
| --- | --- |
| **Audio** | Associez la sortie du PC pour écouter avec le lecteur Sendspin autonome. Sur une installation existante sans affectation, « salon » continue de désigner le PC. |
| [**Pièces**](BUREAU.md#enceintes-du-foyer) | Laissez la page ouverte pour actualiser les lecteurs toutes les 15 secondes. Ajoutez, renommez ou retirez vos pièces. Vous pouvez [reprendre leurs noms depuis Home Assistant](BUREAU.md#importer-les-pièces-de-home-assistant). Associez un lecteur individuel identifiable et réglable par pièce. Le PC peut servir dans une seule pièce, ou dans aucune. |
| [**Commandes Alexa**](BUREAU.md#commandes-alexa) | Synchronisez les pièces que vous souhaitez nommer dans la skill de développement. Une demande Alexa cible une pièce. |
| [**Lecteur Qobuz**](BUREAU.md#diffusion-dans-plusieurs-pièces) | Choisissez une ou plusieurs pièces dans l’EXE. Le volume se règle individuellement. La sélection multiple ne modifie pas les destinations d’Alexa. Le transfert de file reste réservé au pilote Lambda. |
| [**Tunnel Alexa**](BUREAU.md#tunnel-alexa) | Conservez le tunnel rapide à adresse variable ou configurez un tunnel nommé avec le domaine et le jeton du foyer. Seul le relais reçoit les requêtes d’Alexa. |
| [**Diagnostic**](BUREAU.md#vérifications-finales) | Relancez le bilan silencieux de fin d’installation. Il vérifie le serveur, la recherche Qobuz, les lecteurs et volumes, le dernier contrôle de routage Alexa de cette connexion et le démarrage Windows. Confirmez ensuite le son en lançant un titre dans chaque pièce à tour de rôle. |

Les scripts et les fichiers `.cmd` de ce guide concernent la copie de développement. Ils ne sont pas nécessaires pour utiliser l’EXE. **Un seul PC doit gérer la destination d’une même skill.**

## Mettre à jour les noms des pièces pour Alexa

1. Dans **Réglages**, arrêtez le relais. Dans **Pièces**, vérifiez les noms, les lecteurs et les plafonds, puis cliquez sur **Enregistrer les pièces**.
2. Ouvrez **Commandes Alexa**. Cochez les pièces que vous voulez commander à la voix, cliquez sur **Synchroniser la sélection** et confirmez l’envoi à la skill **Studio Maison** du foyer. Le modèle français envoyé à Amazon contient les noms sélectionnés. Choisissez des noms courts et distincts, sans information personnelle.
3. Attendez la confirmation de la compilation et relancez le relais. Après un ajout, un changement de nom ou un retrait, recommencez la synchronisation pour mettre à jour les phrases reconnues. En cas de modèle personnalisé ou de destination inconnue, vérifiez la skill dans la console avant toute autre intervention.

Choisissez de **1 à 20 pièces** pour le modèle vocal. Cette limite vient des douze commandes musicales par pièce et des cinq intentions intégrées du [modèle Alexa](ALEXA.md#commandes-alexa-de-studio-maison). La liste locale peut dépasser 20 pièces. Les pièces laissées de côté restent utilisables depuis **Lecteur Qobuz**.

## Utiliser le PC déjà associé

1. Ouvrez votre session Windows. Si le démarrage automatique est activé, la tâche reprend la VM du kit, attend Music Assistant, puis lance le relais et le lecteur Sendspin si une pièce utilise le PC. Une VM déjà active reste en marche. Le micro du PC n’est pas utilisé. Le PC doit rester allumé et connecté au réseau, même si seules les enceintes réseau diffusent la musique.
2. Dans la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Utilisez **Alexa Simulator**. Le profileur d’intentions de l’onglet Build ne joue aucune musique.
3. Vérifiez **Diagnostic** dans l’EXE, ou [Etat-Alexa-PC.cmd](Etat-Alexa-PC.cmd) depuis les sources. Attendez la confirmation du routage Amazon. Après un changement d’adresse, Amazon peut continuer à utiliser l’ancienne pendant plusieurs minutes. La sonde de routage demande « ouvre studio maison » et vérifie l’adresse et la réponse du relais, sans lancer de musique.
4. Réglez la destination à très faible volume. Dans le simulateur, tapez **ouvre studio maison**. Attendez la réponse « Studio Maison est prêt », puis tapez **joue au salon le titre get lucky daft punk** si le salon est configuré. Pour une pièce nommée « Chambre », essayez **joue dans la chambre le titre get lucky daft punk**. La lecture remplace la file de la pièce choisie.

Après une commande musicale, la conversation se termine. Pour envoyer une autre commande, rouvrez la skill ou saisissez la demande complète. Avec un nom personnalisé, essayez « joue dans la pièce atelier le titre la bohème » en remplaçant « atelier » par le nom enregistré. Les phrases suivantes supposent que le salon et la cuisine font partie des pièces vocales du foyer.

| Action | Phrase à saisir dans Alexa Simulator |
| --- | --- |
| Album | demande à studio maison de jouer au salon l’album random access memories de daft punk |
| Pause | demande à studio maison de mettre la musique en pause au salon |
| Reprise | demande à studio maison de reprendre la lecture au salon |
| Morceau suivant | demande à studio maison de passer au titre suivant au salon |
| Arrêt de la musique | demande à studio maison d’arrêter la musique au salon |
| Cuisine, si configurée | demande à studio maison de jouer dans la cuisine le titre get lucky daft punk |
| Arrêt en cuisine | demande à studio maison d’arrêter la musique dans la cuisine |

**« Stop » seul ferme le dialogue.** Pour couper la musique, nommez la pièce. Le relais refuse de démarrer la lecture si le volume est inconnu ou dépasse le plafond de la pièce. Le [plafond](BUREAU.md#réglages-disponibles) est initialement de **5 %**, réglable de **1 à 5 % sur le PC** et de **1 à 15 % sur une enceinte réseau**. Il agit sur les commandes du lecteur émises par le projet. Vérifiez séparément le niveau de Windows, de l’amplificateur et de l’enceinte.

## Arrêter et reprendre

La tâche démarre à la connexion de l’utilisateur Windows qui a associé le PC. Aucune durée maximale ne lui est imposée. L’ouverture de session permet de déchiffrer le profil Windows et d’utiliser les haut-parleurs. Le relais ne démarre pas avant la connexion et ne désactive ni la veille ni le verrouillage de Windows.

Dans l’EXE, utilisez **Réglages** pour démarrer ou arrêter le relais et activer ou désactiver son démarrage automatique. Depuis les sources, utilisez les lanceurs ci-dessous.

| Action sur ce PC | Lanceur à ouvrir |
| --- | --- |
| Voir le dernier état et l’heure du contrôle | [Etat-Alexa-PC.cmd](Etat-Alexa-PC.cmd) |
| Arrêter maintenant le lecteur autonome et le relais, rétablir la destination Alexa d’origine | [Arreter-Alexa-PC.cmd](Arreter-Alexa-PC.cmd) |
| Reprendre après un arrêt volontaire, sans attendre la prochaine ouverture de session | [Lancer-Alexa-PC.cmd](Lancer-Alexa-PC.cmd) |
| Désactiver les prochains démarrages, sans interrompre la session en cours | [Desactiver-demarrage-Alexa.cmd](Desactiver-demarrage-Alexa.cmd) |
| Réactiver le prochain démarrage | [Activer-demarrage-Alexa.cmd](Activer-demarrage-Alexa.cmd) |

Un arrêt volontaire ne modifie pas l’inscription au démarrage. Pour tout arrêter, coupez d’abord la lecture dans chaque pièce, désactivez le démarrage puis arrêtez le relais. Les enceintes réseau peuvent continuer leur lecture indépendamment du relais. La VM reste disponible pour les autres usages. Pour désactiver aussi les tests sur le compte développeur, passez **Test** sur **Off**.

Le [superviseur](pilote/surveillance_pc.py) surveille le serveur, le tunnel et, si nécessaire, le lecteur autonome. Si le tunnel s’arrête ou échoue à trois sondes consécutives, il relance la connexion sans lancer de morceau. En mode rapide, le relais réinscrit la nouvelle adresse dans Amazon. Un tunnel nommé conserve son adresse et son chemin lors d’une reconnexion. Un arrêt volontaire rétablit le service Amazon d’origine. Si la destination a été modifiée ailleurs, le relais refuse de la remplacer.

Si l’état tarde à changer, vérifiez le réseau, le service VirtualBox et l’accès Amazon. La reprise n’installe rien et ne change pas la carte réseau. Elle peut redémarrer une VM interrompue avant le dernier démarrage de Windows. Une VM en pause ou ayant planté pendant la session actuelle reste à vérifier dans VirtualBox. En cas d’adresse DHCP différente, le kit vérifie la carte de la VM et l’identité du serveur avant d’adresser le jeton à la nouvelle IP.

## Préparer une autre installation Windows

Le code peut être développé sur un second PC avec Git. **Un seul relais à la fois pour une même skill.** Arrêtez le premier et vérifiez que le service de démonstration est rétabli avant de changer de machine. Chaque PC a sa propre configuration privée. Une seule VM suffit sur le même réseau.

Prérequis testés sur Windows x64 avec Python 3.14, Node.js 24 et Music Assistant 2.11.1. Utilisez Python 3.11 ou supérieur avec le lanceur `py`, Node.js et npm. Exécutez les commandes depuis la racine du dépôt dans PowerShell.

```powershell
$racine = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa'
$outils = Join-Path $racine 'outils'
$pc = Join-Path $racine 'pc'
New-Item -ItemType Directory -Force -Path $pc, $outils | Out-Null
npm.cmd install --prefix "$outils" --save-exact --ignore-scripts ask-cli@2.30.7
npm.cmd install --prefix "$pc" --save-exact --ignore-scripts ask-sdk-express-adapter@2.14.0 ask-sdk-core@2.14.0 ask-sdk-model@1.86.0
. .\windows\Studio-Maison.ps1
Receive-CheckedFile 'https://github.com/cloudflare/cloudflared/releases/download/2026.12.2/cloudflared-windows-amd64.exe' (Join-Path $pc 'cloudflared.exe') '6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264'
& "$outils\node_modules\.bin\ask.cmd" configure -p studio-maison
```

Autorisez uniquement le compte Amazon développeur propriétaire de la skill. Répondez **Non** à l’association AWS, qui est inutile pour ce mode. Si le profil ASK existe déjà et fonctionne, sautez sa configuration. Vérifiez que le modèle [fr-FR](pilote/fr-FR.json) est compilé et le mode Test activé. Le point d’entrée initial attendu est celui du modèle Amazon `ReflectorTemplateSkill`. Le lanceur refuse une destination personnalisée ou plusieurs régions.

Pour l’association historique par la commande `--connecter` ci-dessous, activez un seul lecteur Web Sendspin et une seule instance Qobuz. Dans Music Assistant, vérifiez que le lecteur est bien celui du PC voulu. Cette opération remplace l’association locale. Si l’EXE a déjà configuré ce foyer, utilisez ses réglages pour toute modification. Le Skill ID est accessible dans la liste des skills Amazon. L’adresse IPv4 est celle de la VM, sans port ni préfixe.

```powershell
$adresse = Read-Host 'IPv4 de la VM'
$skill = Read-Host 'Skill ID de Studio Maison'
py -3 -B pilote/alexa_pc.py --connecter "$adresse" "$skill"
```

Validez la connexion Home Assistant ouverte dans le navigateur. Au premier lancement, le profil ASK authentifié exécute une simulation privée pour identifier le compte autorisé. Une requête entrante ne peut pas inscrire un utilisateur. Pour le mode Web historique seul, gardez l’onglet ouvert et lancez `py -3 -B pilote/alexa_pc.py --minutes 30` (de 1 à 240 minutes, deux heures par défaut sans option).

## Activer le lecteur autonome

Sur la machine Windows où le kit a créé la VM, arrêtez le relais avant la première association. Le [programme d’installation](windows/Installer-Sendspin.ps1) vérifie l’archive et le binaire [Sendspin CLI pour Windows x64](https://github.com/Sendspin/sendspin-cpp-cli/releases/tag/v1.0.1). Il conserve le lecteur dans le profil Windows.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Installer-Sendspin.ps1 -Lister
py -3 -B pilote/alexa_pc.py --associer-lecteur
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Demarrage-Alexa.ps1 -Activer
```

Le réglage par défaut utilise **Speakers (Realtek(R) Audio)**. Pour une autre sortie, ajoutez `--sortie "portaudio:directsound:Nom exact"` à la commande d’association. L’appairage est limité au client identifié localement sur la VM vérifiée. Le lecteur utilise le port Sendspin 8927 du serveur et requiert un appairage. Aucune règle de pare-feu ni redirection de port n’est ajoutée. Les accès et l’identité d’appairage restent dans le profil utilisateur.

Le démarrage est installé pour ce compte uniquement, sans mot de passe enregistré et sans élévation. Si le Planificateur refuse la création, le script prévoit un raccourci dans le dossier Démarrage. Pour essayer immédiatement, ouvrez **Lancer-Alexa-PC.cmd**. À la prochaine ouverture de session, Windows le fera en arrière-plan. Conservez ce dossier à son emplacement. Avant de déplacer la copie du projet, désactivez le démarrage depuis l’ancienne puis réactivez-le depuis la nouvelle.

## Périmètre des accès

- Le [tunnel rapide Cloudflare](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) ou le [tunnel nommé](https://developers.cloudflare.com/tunnel/get-started/) fait transiter les requêtes de la skill et leurs identifiants techniques. Pour un tunnel nommé, dédiez un nom d’hôte à ce foyer et indiquez comme unique origine HTTP `http://127.0.0.1:17831`. Gardez les interfaces Home Assistant et Music Assistant sur le réseau local.
- Le [relais](pilote/relais_pc.js) utilise les vérificateurs de signature et d’horodatage du SDK Amazon, limite la taille des requêtes et filtre la skill, la langue et le compte. Les doublons sont neutralisés en mémoire. Le [contrôleur](pilote/controle_pc.py) vérifie le lecteur et limite la recherche à l’instance Qobuz associée.
- La [connexion](pilote/connexion_pc.py) utilise le flux de connexion Home Assistant de Music Assistant. Le profil protégé par DPAPI dans la session Windows contient les jetons Music Assistant et, le cas échéant, Cloudflare, l’identité du serveur, les lecteurs, l’empreinte du compte Alexa et la destination à restaurer. ASK CLI gère ses propres accès dans `%USERPROFILE%\.ask`. Ne copiez aucun de ces fichiers dans Git ni dans un autre foyer.
- L’[API Music Assistant](https://contributors.music-assistant.io/api/) est utilisée en HTTP privé sur le port 8095. Le contrôle de l’identifiant du serveur détecte un changement d’instance. Le transport local exige un réseau de confiance. N’ouvrez aucun port du routeur pour cette méthode.
- Le relais crée un [jeton d’intégration Music Assistant](https://github.com/music-assistant/server/blob/2.11.1/music_assistant/controllers/webserver/auth.py) de 365 jours pour le compte associé. Il vérifie chaque jour si un renouvellement est nécessaire et le prépare 30 jours avant l’échéance. Il vérifie et enregistre le nouvel accès avant de révoquer son propre ancien jeton. Des droits révoqués, un long arrêt ou une expiration du compte Amazon ou Qobuz peuvent nécessiter une nouvelle authentification.
- La supervision ne comporte aucune minuterie de session. Avec un tunnel nommé, la première configuration et les changements de destination restent soumis au délai de propagation d’Amazon. Dans les deux modes, le relais Windows fonctionne sans [déploiement Lambda](INSTALLATION.md#3-préparer-laccès-sécurisé-de-ce-foyer).

## Vérifications

Le lecteur autonome a diffusé Qobuz sur les haut-parleurs du PC avec le lecteur Web au repos. Le processus du tunnel rapide a été interrompu pendant la lecture. La file a continué et les commandes Amazon ont fonctionné sur le nouveau tunnel après environ cinq minutes de propagation. La tâche a aussi repris une VM enregistrée en mode silencieux. Le passage au-delà de deux heures a été contrôlé avec une horloge simulée. Pour chaque nouveau foyer, testez séparément les noms synchronisés dans la console, l’écoute simultanée et les commandes au microphone. Le redémarrage physique de Windows, le tunnel nommé avec un domaine réel et les [Phantom dans les deux pièces](DEVIALET.md) restent à vérifier.

Les tests automatisés emploient des données fictives. Pour les rejouer, utilisez la racine du projet.

```powershell
py -3 -B -m unittest discover -s pilote -v
$env:NODE_PATH = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\node_modules'
node --test pilote/test_relais_pc.cjs
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Demarrage.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Reprise.ps1
```
