# Installer Studio Maison 1.1 sur un PC Windows

**[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.1.0/StudioMaison.exe)** · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.1.0/StudioMaison.exe.sha256) · [Version publiée](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/tag/v1.1.0)

**Écoutez Qobuz sur le PC, sur une enceinte réseau ou dans deux pièces au choix.** Studio Maison installe ses outils, accompagne la création du serveur et relie votre skill Alexa à Music Assistant. Vous validez vos comptes et choisissez où la musique doit sortir. Le navigateur peut ensuite être fermé.

| Votre objectif | Où aller |
| --- | --- |
| Mettre à jour la version 1.0 | [Conserver le foyer existant](#mise-à-jour) |
| Préparer un nouveau PC | [Installation en six étapes](#première-installation) |
| Voir les enceintes Wi-Fi ou Ethernet | [Enceintes du foyer](#enceintes-du-foyer) |
| Utiliser une adresse Cloudflare fixe | [Tunnel Alexa](#tunnel-alexa) |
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

Comparez la valeur de **Hash** à la première chaîne du [fichier d’empreinte de la version 1.1.0](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.1.0/StudioMaison.exe.sha256), sans tenir compte des majuscules. Si elles diffèrent, ne lancez pas le fichier.

</details>

## Mise à jour

1. Dans la copie qui gère actuellement Alexa, arrêtez le relais et attendez son arrêt. Si vous passez des scripts du dépôt à l’EXE, désactivez aussi le démarrage automatique de la copie source. Ne lancez jamais deux relais pour la même skill.
2. Quittez Studio Maison et ouvrez le nouvel EXE depuis votre dossier de téléchargement, hors du dossier d’installation. L’EXE conserve la version précédente lors du remplacement et réutilise le profil Windows. Le lecteur du PC reste associé au salon avec un plafond de 5 %.
3. Ouvrez **Pièces** si vous souhaitez ajouter une enceinte, puis **Tunnel Alexa** pour une adresse fixe. Ces deux changements sont facultatifs. Dans **Réglages**, vérifiez le démarrage et relancez le relais. Terminez par **Diagnostic → Tester le foyer**.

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
| Uniquement sur des enceintes réseau | Cliquez sur **Choisir les enceintes**. Affectez le salon et éventuellement la cuisine dans [Pièces](#enceintes-du-foyer). Vous pouvez laisser la sortie Windows vide. |
| Sur le PC et une enceinte réseau | Associez la sortie du PC, puis choisissez **Ce PC** dans une pièce et l’enceinte dans l’autre. |

<details>
<summary>Voir les deux choix de l’écran Audio</summary>

![Association du serveur, choix des enceintes et détection de la sortie Windows](docs/sortie-windows.png)

</details>

### 6. Démarrage

1. Pour une adresse fixe, suivez [Tunnel Alexa](#tunnel-alexa) avant de démarrer. Sans domaine, le tunnel temporaire fonctionne par défaut.
2. Cliquez sur **Activer** pour les prochaines ouvertures de session Windows, puis sur **Démarrer le relais** pour cette session. Confirmez la liaison de la skill de développement du foyer.
3. Restez sur **Démarrage** jusqu’au [test automatique](#vérifications-finales). Consultez le détail sous les boutons de démarrage.

Le PC doit rester allumé, connecté au réseau, avec la session Windows du foyer ouverte. Le démarrage ne lance aucun morceau. Vous pouvez fermer la fenêtre de Studio Maison et le navigateur.

## Enceintes du foyer

**Pièces** interroge Music Assistant sur le serveur associé. **Audio → Détecter** cherche les sorties audio Windows de ce PC. Ces deux listes répondent à des besoins différents.

1. Allumez les enceintes sur le même réseau domestique que Music Assistant. Pour les Phantom, préparez la paire stéréo des 108 dB dans l’application Devialet et laissez la 98 dB indépendante. Consultez le [protocole d’essai Phantom Ultimate](DEVIALET.md).
2. Dans **Music Assistant → Paramètres → Lecteurs → Prise en charge des lecteurs** (*Settings → Players → Player support*), activez le protocole compatible. Selon le matériel, utilisez [AirPlay](https://www.music-assistant.io/player-support/airplay/), [Google Cast](https://www.music-assistant.io/player-support/google-cast/), [DLNA](https://www.music-assistant.io/player-support/dlna/) ou Sonos. Terminez tout appairage demandé et vérifiez le volume. La découverte peut prendre plusieurs minutes.
3. Si le relais fonctionne, utilisez **Réglages → Arrêter le relais** avant de modifier les affectations. Dans **Pièces**, la détection se lance à l’ouverture. Cliquez sur **Actualiser les lecteurs** pour recommencer. Les appareils qui nécessitent une intervention sont signalés sous **Lecteurs à vérifier**.
4. Choisissez un lecteur pour **Salon** et, si nécessaire, un autre pour **Cuisine**. Laissez la cuisine désactivée si vous n’avez qu’un lecteur. Une paire stéréo doit apparaître comme un seul lecteur indépendant. Les groupes Music Assistant, les autres lecteurs Sendspin et les appareils sans identité ou volume vérifiables ne sont pas sélectionnables.
5. Commencez à faible volume. Le plafond initial est de **5 %**. Vous pouvez choisir de **1 à 5 % sur le PC** et de **1 à 15 % sur une enceinte réseau**. Cliquez sur **Enregistrer les pièces**, puis sur **Continuer vers Démarrage** et relancez le relais.

![Exemple de configuration du salon sur le PC et de la cuisine sur une enceinte AirPlay](docs/pieces.png)

Le plafond limite les commandes de Studio Maison sur le curseur du lecteur. Enregistrer un plafond ne change pas le niveau actuel. Si celui-ci est supérieur au plafond ou inconnu, la lecture est bloquée. Vérifiez aussi le volume Windows et les commandes physiques. Une enceinte absente ou remplacée doit être vérifiée avant de la réaffecter. Aucune commande ne bascule automatiquement sur une autre sortie.

Dans **Lecteur Qobuz**, sélectionnez la pièce avant de lancer un résultat. Le bouton **Écouter** remplace la file de cette pièce. Changer de pièce dans l’interface laisse la musique en cours sur la première. Le transfert de file entre pièces reste réservé au [pilote Lambda séparé](INSTALLATION.md).

<details>
<summary>Voir le lecteur Qobuz et le sélecteur de pièce</summary>

![Lecteur Qobuz avec sélection du salon ou de la cuisine, plafond et recherche](docs/lecteur.png)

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

![Exemple de bilan dans Diagnostic avec deux pièces fictives](docs/bilan.png)

Le bilan contrôle l’identité du serveur, l’accès au catalogue Qobuz, les lecteurs affectés, leur niveau et le démarrage Windows de cette copie. Pour Alexa, il utilise le résultat du dernier essai d’ouverture du simulateur sur la connexion active. Il ne modifie ni le volume ni les files d’attente.

- [ ] Dans **Lecteur Qobuz**, choisissez **Salon**. Lancez un morceau à faible volume, vérifiez la provenance du son, puis essayez la pause, la reprise et le titre suivant.
- [ ] Si vous avez configuré **Cuisine**, testez-la séparément et vérifiez que seule la bonne pièce répond.
- [ ] Dans **Console Alexa → Test → Alexa Simulator**, saisissez « ouvre studio maison ». Attendez « Studio Maison est prêt », puis saisissez « joue au salon le titre get lucky daft punk ». Vérifiez le son. Le profileur de l’onglet Build ne diffuse aucune musique.
- [ ] Essayez « demande à studio maison de mettre la musique en pause au salon ». Pour la cuisine, essayez « joue dans la cuisine le titre la bohème » après ouverture de la skill. « Stop » seul ferme le dialogue.
- [ ] À la prochaine ouverture de session Windows, contrôlez la connexion et relancez un titre sans ouvrir le lecteur Web.

Les captures utilisent un foyer de démonstration. La nouvelle version a été contrôlée avec un profil isolé et en lecture seule sur un foyer déjà équipé. Les commandes à deux pièces et le tunnel nommé ont été testés en simulation. Un deuxième PC vierge, le routage sur un domaine Cloudflare réel, le microphone d’un Echo et les Phantom Ultimate restent à valider sur place.

## Réglages disponibles

| Besoin | Où intervenir |
| --- | --- |
| Nom du foyer, démarrage Windows, marche et arrêt du relais | **Réglages**. Fermer la fenêtre laisse le relais actif. |
| Changer les haut-parleurs du PC | **Réglages → Arrêter le relais → Modifier la sortie**. Associez la sortie, vérifiez les affectations dans **Pièces**, puis relancez le relais. |
| Affecter les lecteurs et régler les plafonds | **Pièces**. Salon obligatoire et cuisine facultative. |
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
| Le tunnel nommé ne se connecte pas | Vérifiez le domaine, la route HTTP locale, le jeton et le port 17831. La version 1.1 ne bascule pas sur une adresse aléatoire en cas d’erreur. |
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
