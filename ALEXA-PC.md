# Commander Qobuz depuis la console Alexa

**Avec [Studio Maison 1.5 pour Windows](BUREAU.md)**, suivez **Installation**. L’EXE fournit les composants du relais et utilise la seule source Qobuz disponible dans Music Assistant. Saisissez votre mot de passe Qobuz uniquement dans Music Assistant. L’association du serveur dans l’EXE ne requiert pas de lecteur Web.

**Après la mise à jour**, arrêtez le relais, [synchronisez la sélection](BUREAU.md#commandes-alexa) et testez les phrases avant de le relancer. Cette étape active le dialogue en deux temps même si les pièces et les raccourcis sont inchangés. Un modèle 1.3 ou 1.4 antérieur conserve ses anciennes commandes, mais peut interpréter un nom de pièce seul comme un arrêt.

| Choix dans l’EXE | Fonctionnement du relais |
| --- | --- |
| [**Gestion Alexa**](BUREAU.md#gestion-alexa) | Vérifiez les autorisations du compte développeur et l’état du brouillon français. Arrêtez le relais avant de réparer ou de désactiver la skill. |
| [**Alexa Smart Home**](BUREAU.md#alexa-smart-home) | Choisissez les commandes fixes à créer dans Home Assistant et suivez le guide de liaison à Alexa. |
| **Audio** | Associez la sortie du PC pour écouter avec le lecteur Sendspin autonome. Sur une installation existante sans affectation, « salon » continue de désigner le PC. |
| [**Pièces**](BUREAU.md#enceintes-du-foyer) | Laissez la page ouverte pour actualiser les lecteurs toutes les 15 secondes. Ajoutez, renommez ou retirez vos pièces. Vous pouvez [reprendre leurs noms depuis Home Assistant](BUREAU.md#importer-les-pièces-de-home-assistant). Associez un lecteur individuel identifiable et réglable par pièce. Le PC peut servir dans une seule pièce, ou dans aucune. |
| [**Commandes Alexa**](BUREAU.md#commandes-alexa) | Synchronisez les pièces vocales avec la skill de développement. Vérifiez la reconnaissance avec **Tester les phrases**. |
| [**Conversation**](BUREAU.md#conversation) | Enchaînez plusieurs demandes pendant la courte fenêtre d’écoute, [associez chaque Echo à sa pièce](BUREAU.md#associer-un-echo) et choisissez comment la musique réagit pendant le dialogue. |
| [**Raccourcis**](BUREAU.md#raccourcis) | Associez une phrase à une action et à une pièce. **Préparer une routine** accompagne la [création sur téléphone](BUREAU.md#routines-personnelles). |
| [**Écoute locale**](BUREAU.md#écoute-locale) | Avec votre accord pour cette session, le micro du PC peut détecter le mot « Alexa » et déclencher l’interruption dans une pièce choisie. |
| [**Lecteur Qobuz**](BUREAU.md#diffusion-dans-plusieurs-pièces) | Choisissez une ou plusieurs pièces dans l’EXE. Les [options de lecture](BUREAU.md#commandes-de-lecture) et les réglages de volume concernent une pièce à la fois. La sélection du lecteur est indépendante des destinations vocales. |
| [**Tunnel Alexa**](BUREAU.md#tunnel-alexa) | Conservez le tunnel rapide à adresse variable ou configurez un tunnel nommé avec le domaine et le jeton du foyer. Seul le relais reçoit les requêtes d’Alexa. |
| [**Diagnostic**](BUREAU.md#vérifications-finales) | Relancez le bilan silencieux de fin d’installation. Il vérifie le serveur, la recherche Qobuz, les lecteurs et volumes, le dernier contrôle de routage Alexa de cette connexion et le démarrage Windows. Confirmez ensuite le son en lançant un titre dans chaque pièce à tour de rôle. |

Les commandes PowerShell et les fichiers `.cmd` de ce guide concernent la copie de développement. **Un seul PC doit gérer la destination d’une même skill.**

## Préparer le compte Alexa

1. Dans **Installation → Alexa**, sélectionnez **Connexion Amazon** et autorisez le compte développeur du foyer. Répondez non à la proposition de lier AWS.
2. Relais arrêté, cliquez sur **Installer la skill** et confirmez. L’application recherche un brouillon compatible ou demande sa création, compile le modèle français et active les tests de développement. Si l’activation est différée, terminez l’association du serveur et des lecteurs, puis démarrez le relais. Il fournit alors l’adresse HTTPS du foyer et vérifie le compte par le simulateur Amazon.
3. En cas d’ambiguïté ou de création non confirmée, consultez **Gestion Alexa → Vérifier Alexa** et la console Amazon avant de recommencer. Ne créez pas de second brouillon. Utilisez le [parcours manuel](ALEXA.md#installer-ou-réparer-la-skill) si nécessaire.

La publication de l’EXE sur GitHub n’installe aucune skill publique. Le brouillon appartient au compte développeur du foyer.

## Mettre à jour les noms des pièces pour Alexa

1. Dans **Réglages**, arrêtez le relais. Dans **Pièces**, vérifiez les noms, les lecteurs et les plafonds, puis cliquez sur **Enregistrer les pièces**.
2. Ouvrez **Commandes Alexa**. Cochez les pièces que vous voulez commander à la voix, cliquez sur **Synchroniser la sélection** et confirmez l’envoi à la skill **Studio Maison** du foyer. Le modèle français envoyé à Amazon contient les noms sélectionnés et les phrases des raccourcis associés. Choisissez des noms et des phrases courts et distincts, sans information personnelle.
3. Attendez la confirmation de la compilation. Après un ajout, un changement de nom ou un retrait, recommencez la synchronisation pour mettre à jour les phrases reconnues. En cas de modèle personnalisé ou de destination inconnue, vérifiez la skill dans la console avant toute autre intervention.
4. Si l’activation est différée, démarrez le relais et attendez la confirmation d’Amazon. Lancez [**Tester les phrases**](BUREAU.md#tester-la-reconnaissance). Le profileur d’Amazon analyse un échantillon de demandes écrites en français. Aucune commande ne part vers un lecteur. Vérifiez l’action, la pièce et le paramètre de chaque écart. Le relais doit être actif pour les essais dans **Alexa Simulator**.

Choisissez de **1 à 20 pièces** pour le [modèle vocal](ALEXA.md#commandes-alexa-de-studio-maison). La liste locale peut dépasser 20 pièces. Les pièces laissées de côté restent utilisables depuis **Lecteur Qobuz**.

## Utiliser le PC déjà associé

1. Ouvrez votre session Windows. Si le démarrage automatique est activé, la tâche reprend la VM du kit, attend Music Assistant, puis lance le relais et le lecteur Sendspin si une pièce utilise le PC. Une VM déjà active reste en marche. Le démarrage automatique n’active jamais le micro du PC. Le PC doit rester allumé et connecté au réseau, même si seules les enceintes réseau diffusent la musique.
2. Dans la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask), ouvrez **Studio Maison → Test → Development → French (FR)**. Utilisez **Alexa Simulator**. Le profileur d’intentions de l’onglet Build ne joue aucune musique.
3. Vérifiez **Diagnostic** dans l’EXE, ou [Etat-Alexa-PC.cmd](Etat-Alexa-PC.cmd) depuis les sources. Attendez la confirmation du routage Amazon. Après un changement d’adresse, Amazon peut continuer à utiliser l’ancienne pendant plusieurs minutes. La sonde de routage demande « ouvre studio maison » et vérifie l’adresse et la réponse du relais, sans lancer de musique.
4. Réglez la destination à très faible volume. Dans le simulateur, tapez **ouvre studio maison**. Attendez la réponse « Studio Maison est prêt », puis tapez **joue au salon le titre get lucky daft punk** si le salon est configuré. Pour une pièce nommée « Chambre », essayez **joue dans la chambre le titre get lucky daft punk**. La lecture remplace la file de la pièce choisie.

Si **Enchaîner les commandes** est désactivé, la conversation se termine après une commande musicale. Pour continuer, rouvrez la skill ou saisissez la demande complète. Avec un nom personnalisé, essayez « joue dans la pièce atelier le titre la bohème » en remplaçant « atelier » par le nom enregistré. Les phrases suivantes supposent que le salon et la cuisine font partie des pièces vocales du foyer.

| Action | Phrase à saisir dans Alexa Simulator |
| --- | --- |
| Album | demande à studio maison de jouer au salon l’album random access memories de daft punk |
| Pause | demande à studio maison de mettre la musique en pause au salon |
| Reprise | demande à studio maison de reprendre la lecture au salon |
| Morceau suivant | demande à studio maison de passer au titre suivant au salon |
| Arrêt de la musique | demande à studio maison d’arrêter la musique au salon |
| Cuisine, si configurée | demande à studio maison de jouer dans la cuisine le titre get lucky daft punk |
| Arrêt en cuisine | demande à studio maison d’arrêter la musique dans la cuisine |

**« Stop » seul ferme le dialogue.** Pour arrêter la musique, nommez la pièce. Le relais refuse de démarrer la lecture si le volume est inconnu ou dépasse le plafond de la pièce. Le [plafond](BUREAU.md#réglages-disponibles) démarre à **5 %**. Sans autorisation supplémentaire dans le profil local, le maximum est de 5 % sur le PC et de 15 % sur une enceinte réseau. Le profil peut autoriser un plafond plus élevé pour des sorties précises. Vérifiez séparément le niveau de Windows, de l’amplificateur et de l’enceinte.

## Parler à Studio Maison

**Pour parler en deux temps**, ouvrez Studio Maison et dites seulement « Bureau ». Attendez « Bureau. Que voulez-vous écouter ? » puis répondez « Charles Aznavour », « Joue La Bohème » ou « L’album La Bohème ». Pour préciser la catégorie en plusieurs étapes, dites « L’artiste », attendez la question et donnez son nom. « Annule » abandonne le choix. Une phrase complète avec sa pièce fonctionne toujours.

Le choix ne déclenche ni arrêt ni nouvelle lecture. Il est réservé à la prochaine réponse de cette session sur le même Echo. Il expire à la fermeture du dialogue ou au plus tard après 45 secondes sans réponse. Alexa contrôle sa durée d’écoute, qui peut être plus courte. Si l’anneau s’éteint, rouvrez la skill et redonnez la pièce. Le réglage de baisse temporaire du son à l’ouverture reste indépendant.

**Si le démarrage de la musique prend du temps**, Alexa peut dire « Demande de lecture envoyée. Je n’ai pas encore la confirmation. » Attendez une quinzaine de secondes et vérifiez la pièce avant de répéter. Le relais n’envoie cet avis qu’après l’envoi de la commande de lecture individuelle à Music Assistant. Il poursuit alors l’attente de la réponse du serveur. Il ne rejoue pas la commande et ne prononce pas de deuxième réponse.

Seul le dernier incident ou appel lent de recherche ou de lecture suivi par ce mécanisme est conservé sur le PC, dans `%LOCALAPPDATA%\StudioMaison\Alexa\pc\delai-lecture.json`. Il contient l’opération générique, l’étape, la durée et le résultat. Aucun nom de pièce, titre, texte dicté ou identifiant n’y figure.

**Pour enchaîner des demandes**, activez **Conversation → Enchaîner les commandes → Enregistrer les réglages**. Dites « Alexa, Studio Maison », attendez l’accueil, puis « quel est le titre en cours au salon ». Tant que l’Echo écoute encore, dites par exemple « titre suivant ». Vous n’avez pas besoin de répéter le nom de la skill entre ces deux demandes. Alexa [laisse le micro ouvert quelques secondes](https://developer.amazon.com/en-US/docs/alexa/custom-skills/manage-skill-session-and-session-attributes.html). Après un silence prolongé, [rouvrez la skill](https://developer.amazon.com/en-US/docs/alexa/custom-skills/understanding-how-users-invoke-custom-skills.html) ou dites « Alexa, dis à Studio Maison de mettre la musique en pause au salon ».

**Pour choisir la pièce par défaut d’un Echo**, lancez **Conversation → Détecter un Echo** pendant que le relais est connecté. Dans les 90 secondes, ouvrez Studio Maison uniquement sur cet Echo. Vérifiez l’appareil détecté, donnez-lui un nom local, choisissez une pièce vocale et cliquez sur **Associer cet Echo**. Répétez la procédure pour chaque Echo. Pour déplacer un appareil, cliquez d’abord sur **Retirer**. Si la détection est ambiguë ou expire, recommencez avec un seul appareil.

**Pour créer un raccourci**, arrêtez le relais et utilisez **Raccourcis → Nouveau raccourci**. Associez par exemple « ambiance jazz » à la playlist Jazz du salon. Enregistrez, synchronisez la pièce dans **Commandes Alexa** puis relancez le relais. Après ouverture de la skill, dites « ambiance jazz ». Le raccourci vise toujours la pièce enregistrée dans sa fiche, même depuis un Echo associé à une autre pièce. Vous pouvez créer jusqu’à 50 raccourcis dans ce foyer. Employez des phrases courtes et distinctes, sans mot de réveil ni nom de skill, avec les nombres en lettres.

**Pour déclencher une phrase fixe sans dire « Studio Maison »**, choisissez l’un des deux parcours suivants. Testez d’abord une seule action à faible volume et évitez d’utiliser la même expression pour une routine et un script.

- **Routine personnelle.** Dans **Raccourcis → Préparer une routine**, choisissez un raccourci synchronisé. Sur le téléphone, vérifiez les routines existantes avant d’enregistrer le déclencheur et l’action personnalisée. [Confirmez ensuite le test sur le PC](BUREAU.md#routines-personnelles). L’EXE ne peut pas consulter les routines du compte.
- **Script Home Assistant.** Ouvrez [**Alexa Smart Home**](BUREAU.md#alexa-smart-home). Après association, sélectionnez les scripts dans l’aperçu puis confirmez **Synchroniser la sélection**. Dans **Liaison Alexa**, suivez les [étapes Nabu Casa](https://support.nabucasa.com/hc/en-us/articles/25619363899677-Configuring-Amazon-Alexa-to-work-with-Home-Assistant) pour exposer uniquement les scripts choisis et lier la skill **Home Assistant Smart Home** à Amazon. Un abonnement peut être nécessaire. Vérifiez la découverte sur le téléphone. Si le script porte ce nom, essayez « Alexa, active Pause musique salon ».

Les scripts correspondent à des actions prédéfinies. Le relais 1.5 doit rester actif pour recevoir leurs événements. Pour rechercher librement un titre ou demander le morceau en cours, ouvrez la skill Studio Maison. Après avoir modifié les pièces ou raccourcis, vérifiez séparément le modèle vocal, les scripts Home Assistant et les routines du téléphone.

## Pendant une interaction

Pour essayer l’interruption automatique, lancez une piste Qobuz à faible niveau sur un lecteur individuel. Dites « Alexa, Studio Maison » et attendez l’accueil. L’ouverture de la skill déclenche l’interruption. Une routine ou une commande complète peut arriver directement au relais sans cette étape. Un lecteur déjà en pause, non vérifiable ou intégré à un groupe ne doit pas être repris automatiquement.

- **Conversation → Pendant la conversation** propose **Inchangé**, **Pause** ou **Atténuer**. Choisissez les pièces concernées, puis enregistrez. La réduction de 20 à 100 % s’applique au niveau en cours du lecteur. Sur un Echo associé, seule sa pièce peut être interrompue si elle est cochée. Un Echo non associé peut interrompre toutes les pièces cochées.
- **Reprise automatique** permet au relais de reprendre la lecture ou de rétablir le niveau après un délai de 0 à 10 secondes à la fin ou à l’expiration du dialogue. La fin de la session Alexa peut différer de la fin de la réponse parlée. La reprise suppose que le relais a lui-même interrompu une lecture Qobuz et que la pièce, le lecteur, la file, le titre, le niveau et l’état restent compatibles. Une pause volontaire ou un arrêt doivent rester prioritaires. Si vous désactivez la reprise, la musique reste en pause ou au niveau réduit.
- **Pour une question à Alexa hors de Studio Maison**, la skill ne reçoit [aucune notification générale de réveil de l’Echo](https://developer.amazon.com/en-US/docs/alexa/custom-skills/request-types-reference.html). L’option **Écoute locale** utilise séparément le micro par défaut du PC. Après avoir réglé **Pause** ou **Atténuer**, sélectionnez une pièce cochée et une durée de 3 à 20 secondes, puis donnez votre accord et cliquez sur **Activer le micro**. L’interruption se déclenche si le PC entend « Alexa ». Ce délai fixe peut être plus court ou plus long que la réponse. Une détection manquée ou involontaire est possible.
- Le traitement du mot se fait sur le PC, sans enregistrer ni envoyer le son ou sa transcription. La détection nécessite un moteur vocal Windows compatible et le relais actif. **Échap**, **Couper le micro**, la réduction ou la fermeture de la fenêtre arrêtent l’écoute. L’activation est à refaire à chaque session.

## Commandes de lecture

Ouvrez **Commandes Alexa → Voir les exemples** pour retrouver les phrases du foyer. Après « ouvre studio maison », essayez une phrase à la fois. Ces exemples supposent que le salon et la cuisine sont synchronisés.

| Exemple à dire | Effet attendu |
| --- | --- |
| « Mets du Daft Punk au salon » | Recherche de l’artiste sur la source Qobuz associée. |
| « Mets en pause dans le salon » puis « relance la musique au salon » | Pause, puis reprise de la file en pause. Rouvrez la skill entre les demandes si Alexa a cessé d’écouter. |
| « Coupe le son au salon » ou « remets le son au salon » | Activation ou retrait de la sourdine si le lecteur le permet. Si le volume passe à zéro, demandez un niveau précis et faible pour le rétablir. |
| « Quel est le titre en cours au salon » | Titre et artiste disponibles pour le morceau Qobuz en lecture ou en pause. |
| « Active la lecture aléatoire au salon » ou « désactive la lecture aléatoire au salon » | Modification de l’ordre des titres de la file Qobuz. |
| « Répète ce titre au salon », « répète la file au salon » ou « arrête la répétition au salon » | Boucle sur le titre, sur la file entière ou retour à la lecture normale. Pour répéter un album seul, lancez d’abord cet album dans une file dédiée. |
| « Ajoute au salon le titre Get Lucky » | Ajout du titre à la file sans remplacer la lecture. |
| « Ajoute ce titre aux favoris au salon » | Ajout du titre courant aux favoris de Music Assistant. Selon vos réglages, cette action peut aussi modifier votre bibliothèque Qobuz. |
| « Arrête la musique dans dix minutes au salon » ou « annule la minuterie au salon » | Programmation ou annulation d’un arrêt pour cette pièce. |
| « Transfère la musique du salon vers la cuisine » | La file Qobuz du salon remplace celle de la cuisine. Le salon se tait. |
| « Joue partout le titre Get Lucky » | Diffusion dans toutes les pièces vocales, indépendamment des cases sélectionnées dans le lecteur de l’EXE. |

**Pièce implicite.** La pièce nommée dans la demande est prioritaire. Sans nom de pièce, « titre suivant » utilise la pièce de l’Echo associé. Depuis un Echo non associé, le relais reprend la dernière pièce vocale commandée avec succès ou la seule pièce vocale disponible. Après un transfert, la pièce mémorisée est celle d’arrivée. Une demande collective ne change pas cette mémoire. En cas de doute, nommez la pièce.

**File Qobuz.** Pour ajouter un titre, changer l’ordre ou répéter la lecture, utilisez une file classique composée de titres vérifiables de l’instance Qobuz associée. Quittez le mode dynamique de Music Assistant. Une file mixte peut bloquer la commande.

**Minuterie.** Demandez de 1 à 180 minutes pendant la lecture de Qobuz. Laissez le PC allumé et le relais automatique en marche. À l’échéance, le relais revérifie le lecteur et la provenance de la file. Un changement de source, de pièce ou un arrêt du PC peut empêcher l’arrêt programmé. La minuterie de lecture ne limite pas la durée de la connexion Alexa.

**Transfert.** Les deux lecteurs doivent être distincts, allumés, indépendants et sous leurs plafonds. Le départ doit lire une file de titres Qobuz vérifiables. Le transfert natif de Music Assistant remplace l’ancienne file de destination au repos ou en pause. Dans un profil local où `transfert_en_cours` vaut `true`, la demande explicite de transfert remplace aussi une lecture en cours. La commande ne vide aucune file au préalable. Évitez les commandes simultanées depuis un autre appareil. Contrôlez les deux lecteurs avant de répéter une demande dont le résultat est incertain.

**Diffusion simultanée.** « Partout » désigne toutes les pièces vocales, même si une seule est configurée. Pour plusieurs pièces, le relais utilise le groupe permanent compatible correspondant exactement à ces pièces, ou démarre des lectures indépendantes en l’absence de groupe. Les appareils et le compte Qobuz peuvent limiter la diffusion ou la synchronisation. Le lecteur Windows permet de sélectionner un sous-ensemble à la demande. Réglez le volume pièce par pièce. Consultez le [guide de diffusion](BUREAU.md#diffusion-dans-plusieurs-pièces) pour préparer un groupe à membres fixes.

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

Un arrêt volontaire ne modifie pas l’inscription au démarrage. Pour tout arrêter, coupez d’abord la lecture dans chaque pièce, désactivez le démarrage puis arrêtez le relais. Les enceintes réseau peuvent continuer leur lecture indépendamment du relais. La VM reste disponible pour les autres usages. **Gestion Alexa → Désactiver la skill** coupe la liaison de développement sans supprimer le brouillon. Les scripts Home Assistant et les routines du téléphone se retirent séparément.

Le [superviseur](pilote/surveillance_pc.py) surveille le serveur, le tunnel et, si nécessaire, le lecteur autonome. Si le tunnel s’arrête ou échoue à trois sondes consécutives, il relance la connexion sans lancer de morceau. En mode rapide, le relais réinscrit la nouvelle adresse dans Amazon. Un tunnel nommé conserve son adresse et son chemin lors d’une reconnexion. Un arrêt volontaire rétablit le service Amazon d’origine. Si la destination a été modifiée ailleurs, le relais refuse de la remplacer.

Si l’état tarde à changer, vérifiez le réseau, le service VirtualBox et l’accès Amazon. La reprise n’installe rien et ne change pas la carte réseau. Elle peut redémarrer une VM interrompue avant le dernier démarrage de Windows. Une VM en pause ou ayant planté pendant la session actuelle reste à vérifier dans VirtualBox. En cas d’adresse DHCP différente, le kit vérifie la carte de la VM et l’identité du serveur avant d’adresser le jeton à la nouvelle IP.

## Préparer une autre installation Windows

Le code peut être développé sur un second PC avec Git. **Un seul relais à la fois pour une même skill.** Arrêtez le premier et vérifiez que la destination initiale est rétablie avant de changer de machine. Les brouillons créés sans destination initiale par l’EXE sont reconnus grâce à une preuve privée sur le PC de création. Git ne transporte ni cette preuve ni les autorisations du foyer. Une seule VM suffit sur le même réseau.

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

Autorisez uniquement le compte Amazon développeur propriétaire de la skill. Répondez **Non** à l’association AWS, qui est inutile pour ce mode. Si le profil ASK existe déjà et fonctionne, sautez sa configuration. Pour le parcours historique depuis les sources, vérifiez que le [modèle du kit](pilote/fr-FR.json) est compilé et le mode Test activé. Le point d’entrée initial de ce parcours est le service de démonstration Amazon `ReflectorTemplateSkill`. Un brouillon sans point d’entrée n’est accepté qu’avec la preuve de création locale du kit. Le lanceur refuse une destination externe ou plusieurs régions. Dans l’EXE, utilisez **Synchroniser la sélection** pour mettre à jour le modèle du foyer.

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
- La [mémoire du relais](pilote/memoire_pc.py) conserve la dernière pièce et les minuteries dans un fichier protégé par le compte Windows du foyer. Ces réglages ne sont pas inclus dans l’EXE distribué.
- Les [réglages de conversation](pilote/dialogue_pc.py) et les associations d’Echo sont protégés dans le profil Windows du foyer. Les noms locaux des Echo servent à les repérer dans l’application. La synchronisation transmet les phrases des [raccourcis](pilote/raccourcis_pc.py) des pièces sélectionnées à Amazon. Évitez les noms et expressions contenant des informations personnelles.
- **Alexa Smart Home** nécessite un jeton administrateur Home Assistant dédié. Windows le protège avec DPAPI. Le [client local](pilote/smart_home.py) utilise HTTP et l’[écoute sortante](pilote/ecoute_ha.py) utilise WebSocket sans chiffrement sur le réseau privé du foyer. Vérifiez l’adresse et le port avant autorisation. Ne transmettez ce jeton ni à Amazon ni au dépôt. Aucun port entrant supplémentaire n’est ouvert.
- L’[API Music Assistant](https://contributors.music-assistant.io/api/) est utilisée en HTTP privé sur le port 8095. Le contrôle de l’identifiant du serveur détecte un changement d’instance. Le transport local exige un réseau de confiance. N’ouvrez aucun port du routeur pour cette méthode.
- Le relais crée un [jeton d’intégration Music Assistant](https://github.com/music-assistant/server/blob/2.11.1/music_assistant/controllers/webserver/auth.py) de 365 jours pour le compte associé. Il vérifie chaque jour si un renouvellement est nécessaire et le prépare 30 jours avant l’échéance. Il vérifie et enregistre le nouvel accès avant de révoquer son propre ancien jeton. Des droits révoqués, un long arrêt ou une expiration du compte Amazon ou Qobuz peuvent nécessiter une nouvelle authentification.
- La supervision ne comporte aucune minuterie de session. Avec un tunnel nommé, la première configuration et les changements de destination restent soumis au délai de propagation d’Amazon. Dans les deux modes, le relais Windows fonctionne sans [déploiement Lambda](INSTALLATION.md#3-préparer-laccès-sécurisé-de-ce-foyer).

## Vérifications

Le lecteur autonome a diffusé Qobuz sur les haut-parleurs du PC avec le lecteur Web au repos. Le processus du tunnel rapide a été interrompu pendant la lecture. La file a continué et les commandes Amazon ont fonctionné sur le nouveau tunnel après environ cinq minutes de propagation. La tâche a aussi repris une VM enregistrée en mode silencieux. Le passage au-delà de deux heures a été contrôlé avec une horloge simulée. Pour chaque nouveau foyer, testez séparément les noms synchronisés dans la console, l’écoute simultanée et les commandes au microphone. Le redémarrage physique de Windows, le tunnel nommé avec un domaine réel et les [Phantom dans les deux pièces](DEVIALET.md) restent à vérifier.

Pour la 1.5, le diagnostic en lecture seule a reconnu une skill existante et son activation. La création sur un compte vierge, la réparation, le retrait et les scripts Home Assistant ont été testés en simulation. La liaison à Home Assistant Smart Home, les routines du téléphone et les essais sur Echo demandent une vérification sur place.

Les tests automatisés emploient des données fictives. Pour les rejouer, utilisez la racine du projet.

```powershell
py -3 -B -m unittest discover -s pilote -v
$env:NODE_PATH = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\node_modules'
node --test pilote/test_relais_pc.cjs pilote/test_evenements_ha.cjs
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Demarrage.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\windows\Tests-Reprise.ps1
```
