# Commander Qobuz depuis la console Alexa

Dans ce mode de développement, **le salon désigne le lecteur Web du PC**. La cuisine et les transferts sont désactivés. Le relais utilise la session Qobuz déjà configurée dans Music Assistant. Il ne demande aucun mot de passe Qobuz.

## Utiliser le PC déjà associé

1. Démarrez la VM avec [Installer-Studio.cmd](Installer-Studio.cmd) si nécessaire. Dans Home Assistant, ouvrez Music Assistant dans le navigateur associé. Activez **Play on this device** et vérifiez **This device** en bas de l’écran. Gardez cet onglet ouvert. Choisissez un volume initial faible, par exemple 4 % dans le lecteur.
2. Dans la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Utilisez **Alexa Simulator**. Le profileur d’intentions de l’onglet Build ne joue aucune musique.
3. Lancez [Lancer-Alexa-PC.cmd](Lancer-Alexa-PC.cmd). Attendez le message de connexion avant de tester. La préparation du tunnel et la prise en compte par Amazon peuvent demander une minute. Laissez le lanceur ouvert.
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

La session dure deux heures par défaut. Utilisez [Arreter-Alexa-PC.cmd](Arreter-Alexa-PC.cmd) pour la fermer plus tôt. L’arrêt ferme le tunnel et rétablit le service de démonstration de la skill. Mettez le morceau sur pause séparément si nécessaire. Le réglage **Test → Development** reste disponible sur le compte développeur. Passez-le sur **Off** si vous souhaitez désactiver les tests.

Une nouvelle ouverture du lanceur crée une autre adresse temporaire. Si Amazon répond « Launch Request » ou « Intent » au lieu de parler du PC, terminez l’ancien dialogue et rouvrez la skill après la connexion du relais. En cas de coupure, relancez le programme ou le script d’arrêt depuis le même profil Windows pour rétablir la configuration. Si la destination a été modifiée ailleurs, le lanceur refuse de la remplacer.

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

Validez la connexion Home Assistant ouverte dans le navigateur. Au premier lancement, le profil ASK authentifié exécute une simulation privée pour identifier le compte autorisé. Une requête entrante ne peut pas inscrire un utilisateur. Recommencez l’association après changement de lecteur, de serveur, d’adresse IP ou expiration des accès. Pour une session d’une autre durée, lancez `py -3 -B pilote/alexa_pc.py --minutes 30` (de 1 à 240 minutes).

## Périmètre des accès

- Le [tunnel temporaire Cloudflare](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) fait transiter les requêtes de la skill et leurs identifiants techniques. Seule la route du relais est desservie. Les interfaces de Home Assistant et de Music Assistant restent sur le réseau local.
- Le [relais](pilote/relais_pc.js) utilise les vérificateurs de signature et d’horodatage du SDK Amazon, limite la taille des requêtes et filtre la skill, la langue et le compte. Les doublons sont neutralisés en mémoire. Le [contrôleur](pilote/controle_pc.py) vérifie le lecteur et limite la recherche à l’instance Qobuz associée.
- La [connexion](pilote/connexion_pc.py) utilise le flux de connexion Home Assistant de Music Assistant. Le jeton, l’identité du serveur, le lecteur, l’empreinte du compte Alexa et la destination à restaurer sont protégés par DPAPI dans le profil Windows. ASK CLI gère ses propres accès dans `%USERPROFILE%\.ask`. Ne copiez aucun de ces fichiers dans Git.
- L’[API Music Assistant](https://contributors.music-assistant.io/api/) est utilisée en HTTP privé sur le port 8095. Le contrôle de l’identifiant du serveur détecte un changement d’instance. Le transport local exige un réseau de confiance. N’ouvrez aucun port du routeur pour cette méthode.
- Cette session de développement est distincte du [déploiement à deux enceintes avec AWS](INSTALLATION.md#3-préparer-laccès-sécurisé-de-ce-foyer). Elle ne constitue pas un service permanent.

## Vérifications

Dans la console française, la recherche d’un titre et celle d’un album ont commandé le lecteur du PC. La source Qobuz, l’écoute sur les haut-parleurs, la pause, la reprise et le changement de piste ont été vérifiés. Une demande de transfert a été refusée. Le test « stop » a fermé le dialogue sans interrompre le morceau. Le microphone et les Phantom n’ont pas été testés.

Les tests automatisés emploient des données fictives. Pour les rejouer, utilisez la racine du projet.

```powershell
py -3 -B -m unittest discover -s pilote -v
$env:NODE_PATH = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\node_modules'
node --test pilote/test_relais_pc.cjs
```
