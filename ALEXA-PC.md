# Commander Qobuz depuis la console Alexa

Avec [StudioMaison.exe](BUREAU.md), les composants locaux sont fournis et les actions sont accessibles depuis **Installation** et **Réglages**. Les commandes de préparation manuelle ci-dessous concernent la copie de développement.

Dans ce mode de développement, **le salon désigne le lecteur associé au PC**. Le lecteur Sendspin autonome fonctionne sans onglet Chrome. La cuisine et les transferts sont désactivés. Le relais utilise la session Qobuz déjà configurée dans Music Assistant. Il ne demande aucun mot de passe Qobuz.

## Utiliser le PC déjà associé

1. Ouvrez votre session Windows. La tâche démarre la VM existante en arrière-plan si elle est éteinte ou enregistrée, attend Music Assistant, puis lance **Studio Maison PC**. Une VM déjà active reste en marche. Le micro du PC n’est pas utilisé. Le PC doit rester allumé et connecté au réseau.
2. Dans la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Utilisez **Alexa Simulator**. Le profileur d’intentions de l’onglet Build ne joue aucune musique.
3. Vérifiez [Etat-Alexa-PC.cmd](Etat-Alexa-PC.cmd). Attendez **connecté**. Après une nouvelle adresse de tunnel, Amazon peut continuer à utiliser l’ancienne pendant plusieurs minutes. Le premier test automatique dit uniquement « ouvre studio maison ». Il vérifie l’adresse et la réponse du relais, sans musique.
4. Dans le simulateur, tapez **ouvre studio maison**. Attendez la réponse « Studio Maison est prêt », puis tapez **joue au salon le titre get lucky daft punk**. Une nouvelle recherche remplace la file de lecture du PC.

Après une commande musicale, la conversation se termine. Pour envoyer une autre commande, rouvrez la skill ou saisissez la demande complète.

| Action | Phrase à saisir dans Alexa Simulator |
| --- | --- |
| Album | demande à studio maison de jouer au salon l’album random access memories de daft punk |
| Pause | demande à studio maison de mettre la musique en pause au salon |
| Reprise | demande à studio maison de reprendre la lecture au salon |
| Morceau suivant | demande à studio maison de passer au titre suivant au salon |
| Arrêt de la musique | demande à studio maison d’arrêter la musique au salon |

**« Stop » seul ferme le dialogue.** Pour couper la musique, nommez le salon. Le relais refuse les démarrages si le niveau du lecteur dépasse 5 % ou est inconnu. Le plafond agit sur la commande logicielle du lecteur, indépendamment du réglage Windows. En cas de doute sur la sortie audio, mettez le lecteur sur pause et vérifiez le mélangeur Windows.

## Arrêter et reprendre

La tâche démarre à la connexion de l’utilisateur Windows qui a associé le PC. Aucune durée maximale ne lui est imposée. L’ouverture de session permet de déchiffrer le profil Windows et d’utiliser les haut-parleurs. Le relais ne démarre pas avant la connexion et ne désactive ni la veille ni le verrouillage de Windows.

| Action sur ce PC | Lanceur à ouvrir |
| --- | --- |
| Voir le dernier état et l’heure du contrôle | [Etat-Alexa-PC.cmd](Etat-Alexa-PC.cmd) |
| Arrêter maintenant le lecteur autonome et le relais, rétablir la destination Alexa d’origine | [Arreter-Alexa-PC.cmd](Arreter-Alexa-PC.cmd) |
| Reprendre après un arrêt volontaire, sans attendre la prochaine ouverture de session | [Lancer-Alexa-PC.cmd](Lancer-Alexa-PC.cmd) |
| Désactiver les prochains démarrages, sans interrompre la session en cours | [Desactiver-demarrage-Alexa.cmd](Desactiver-demarrage-Alexa.cmd) |
| Réactiver le prochain démarrage | [Activer-demarrage-Alexa.cmd](Activer-demarrage-Alexa.cmd) |

Un arrêt volontaire ne modifie pas l’inscription au démarrage. Pour tout arrêter, désactivez le démarrage puis arrêtez le relais. La VM reste disponible pour les autres usages. Pour désactiver aussi les tests sur le compte développeur, passez **Test** sur **Off**.

Le [superviseur](pilote/surveillance_pc.py) surveille le lecteur, la sortie audio et le tunnel. Si le tunnel s’arrête ou échoue à trois sondes consécutives, il relance le relais et réinscrit l’adresse dans Amazon sans redémarrer le lecteur. Il ne relance aucun morceau automatiquement. Si la destination a été modifiée ailleurs, il refuse de la remplacer. Après une fermeture brutale, la prochaine ouverture du lanceur vérifie la destination précédente et tente de la rétablir avant de reconnecter le PC.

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

Pour associer le PC, activez un seul lecteur Web Sendspin et une seule instance Qobuz. Dans Music Assistant, vérifiez que le lecteur est bien celui du PC voulu. Saisissez les informations locales à l’invite suivante. Le Skill ID est accessible dans la liste des skills Amazon. L’adresse IPv4 est celle de la VM, sans port ni préfixe.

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

- Le [tunnel temporaire Cloudflare](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) fait transiter les requêtes de la skill et leurs identifiants techniques. Seule la route du relais est desservie. Les interfaces de Home Assistant et de Music Assistant restent sur le réseau local.
- Le [relais](pilote/relais_pc.js) utilise les vérificateurs de signature et d’horodatage du SDK Amazon, limite la taille des requêtes et filtre la skill, la langue et le compte. Les doublons sont neutralisés en mémoire. Le [contrôleur](pilote/controle_pc.py) vérifie le lecteur et limite la recherche à l’instance Qobuz associée.
- La [connexion](pilote/connexion_pc.py) utilise le flux de connexion Home Assistant de Music Assistant. Le jeton, l’identité du serveur, le lecteur, l’empreinte du compte Alexa et la destination à restaurer sont protégés par DPAPI dans le profil Windows. ASK CLI gère ses propres accès dans `%USERPROFILE%\.ask`. Ne copiez aucun de ces fichiers dans Git.
- L’[API Music Assistant](https://contributors.music-assistant.io/api/) est utilisée en HTTP privé sur le port 8095. Le contrôle de l’identifiant du serveur détecte un changement d’instance. Le transport local exige un réseau de confiance. N’ouvrez aucun port du routeur pour cette méthode.
- Le relais crée un [jeton d’intégration Music Assistant](https://github.com/music-assistant/server/blob/2.11.1/music_assistant/controllers/webserver/auth.py) de 365 jours pour le compte associé. Il vérifie chaque jour si un renouvellement est nécessaire et le prépare 30 jours avant l’échéance. Il vérifie et enregistre le nouvel accès avant de révoquer son propre ancien jeton. Des droits révoqués, un long arrêt ou une expiration du compte Amazon ou Qobuz peuvent nécessiter une nouvelle authentification.
- La supervision ne comporte aucune minuterie de session. Le [Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) reste un service de développement à adresse variable, sans garantie de disponibilité. Un nom de domaine stable nécessiterait un tunnel configuré à cet effet. Ce mode reste distinct du [déploiement à deux enceintes avec AWS](INSTALLATION.md#3-préparer-laccès-sécurisé-de-ce-foyer).

## Vérifications

Le lecteur autonome a diffusé Qobuz sur les haut-parleurs du PC avec le lecteur Web au repos. Le processus du tunnel a été interrompu pendant la lecture. La file a continué et les commandes Amazon ont fonctionné sur le nouveau tunnel après environ cinq minutes de propagation. La tâche a aussi repris une VM enregistrée en mode silencieux. Le passage au-delà de deux heures a été contrôlé avec une horloge simulée. Le redémarrage physique de Windows, le microphone et les Phantom restent à vérifier.

Les tests automatisés emploient des données fictives. Pour les rejouer, utilisez la racine du projet.

```powershell
py -3 -B -m unittest discover -s pilote -v
$env:NODE_PATH = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\node_modules'
node --test pilote/test_relais_pc.cjs
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Demarrage.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Reprise.ps1
```
