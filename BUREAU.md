# Installer Studio Maison 1.0 sur un PC Windows

**[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.0.0/StudioMaison.exe)** · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.0.0/StudioMaison.exe.sha256) · [Version publiée](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/tag/v1.0.0)

**Ce guide aboutit à la lecture de Qobuz sur les haut-parleurs du PC.** L’EXE installe l’application et ses outils. Le premier jour, il reste à installer le serveur, autoriser les comptes et choisir la sortie. Une fois la configuration terminée, le lecteur autonome peut fonctionner sans onglet Chrome.

| Votre objectif | Où aller |
| --- | --- |
| Préparer un nouveau PC | [Installation en six étapes](#première-installation) |
| Voir les enceintes Wi-Fi ou Ethernet | [Enceintes du foyer](#enceintes-du-foyer) |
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

Comparez la valeur de **Hash** à la première chaîne du [fichier d’empreinte de la version 1.0.0](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/download/v1.0.0/StudioMaison.exe.sha256), sans tenir compte des majuscules. Si elles diffèrent, ne lancez pas le fichier.

</details>

## Première installation

Ouvrez **StudioMaison.exe → Installer et ouvrir**. Retrouvez ensuite **Studio Maison** dans le menu Démarrer. Sur un PC déjà associé, l’application ouvre le tableau de bord. Pour reprendre une étape, sélectionnez **Installation** dans la barre latérale.

![Les six étapes de Studio Maison sur un foyer de démonstration](docs/installation.png)

### 1. Foyer

Indiquez un nom court, par exemple « Maison », puis cliquez sur **Continuer** pour l’enregistrer. Ce nom identifie l’installation dans l’application Windows.

### 2. Serveur

1. Cliquez sur **Vérifier le PC**. Si plusieurs cartes sont proposées, sélectionnez celle du réseau domestique.
2. Choisissez **Installer le serveur** et validez l’installation Oracle si elle est proposée. Si la VM du kit existe, choisissez **Reprendre le serveur**.
3. Restez sur cet écran pendant la détection. Le premier démarrage peut prendre 20 minutes. Si l’adresse manque, utilisez **Détecter la VM**. Attendez l’adresse IPv4 privée du serveur et vérifiez le port proposé, 80 ou 8123.

Si vous avez déjà Home Assistant, vérifiez l’instance à utiliser avant de créer une autre VM. L’adresse manuelle permet d’ouvrir un serveur local. La reprise automatique complète de la version 1.0 s’appuie sur la VM créée par le kit.

### 3. Qobuz

1. **Ouvrir Home Assistant** — Sur une nouvelle installation, créez immédiatement le compte propriétaire local et terminez l’accueil jusqu’au tableau de bord.
2. **Ajouter l’intégration** — Choisissez Music Assistant, installez et démarrez l’application officielle ou sélectionnez l’instance déjà détectée. Si le lien ne fonctionne pas, suivez **Paramètres → Appareils et services → Ajouter une intégration → Music Assistant** dans Home Assistant.
3. **Ouvrir Music Assistant** — Choisissez l’expérience complète. Dans **Paramètres → Musique → Ajouter une source musicale**, choisissez Qobuz et saisissez les identifiants dans Music Assistant uniquement.
4. Dans le sélecteur de lecteurs, activez **Lire sur cet appareil → Activer** (*Play on this device → Enable*). Sélectionnez **Cet appareil** (*This device*). Réglez le lecteur et Windows à faible volume avant le premier essai. Lancez un morceau et vérifiez la provenance Qobuz, puis mettez-le en pause.

**Gardez cet onglet ouvert jusqu’à l’association de l’étape 5.** L’EXE attend exactement un lecteur Web Sendspin actif et disponible et une seule instance Qobuz disponible. Si plusieurs navigateurs ont activé leur lecteur, désactivez les lecteurs Web inutiles avant de continuer.

### 4. Alexa

1. Cliquez sur **Connexion Amazon**. Dans le navigateur, autorisez l’outil officiel ASK CLI avec le compte développeur du foyer. Revenez dans sa fenêtre, confirmez la connexion, puis répondez non à la proposition de lier AWS. Le mode PC n’exige pas de déploiement Lambda.
2. Choisissez **Retrouver ma skill**. Si elle existe, réutilisez la bonne skill. Sinon, cliquez sur **Créer une skill** et terminez sa création dans la [console Amazon](https://developer.amazon.com/alexa/console/ask).
3. Pour une nouvelle skill, choisissez **Studio Maison**, **French (FR)**, **Music & Audio**, **Custom**, **Provision your own**, puis **Start from Scratch**.
4. Revenez dans Studio Maison. Retrouvez la skill ou collez son **Skill ID**. Cliquez sur **Configurer et compiler** et attendez la confirmation. Vérifiez **Test → Development → French (FR)** dans la console.

L’import automatique protège les modèles personnalisés. En cas de refus, vérifiez le compte, la langue et le brouillon dans le [guide Alexa](ALEXA.md). Ne remplacez pas une autre skill du foyer. Pour cet usage personnel, laissez la skill en développement sans la publier sur le store.

### 5. Audio

1. Cliquez sur **Associer le serveur**, puis validez la connexion Home Assistant dans le navigateur.
2. Ouvrez **Sortie audio Windows**. Si nécessaire, cliquez sur **Détecter** pour actualiser les sorties DirectSound. Choisissez la sortie reliée aux haut-parleurs de ce PC. Évitez une sortie virtuelle ou un téléviseur sélectionné par erreur.
3. Cliquez sur **Associer cette sortie** et confirmez. Le lecteur autonome Sendspin utilise cette sortie. Après l’association, vous pouvez fermer l’onglet du lecteur Web.

<details>
<summary>Voir où choisir les haut-parleurs du PC</summary>

![Écran Audio avant l’association, avec le bouton Détecter à droite de la liste des sorties Windows](docs/sortie-windows.png)

</details>

### 6. Démarrage

Cliquez sur **Activer** pour les prochaines ouvertures de session Windows, puis sur **Démarrer le relais** pour cette session. Acceptez la liaison de la skill de développement au relais HTTPS si elle correspond à votre foyer. Attendez **En ligne** et effectuez l’essai ci-dessous.

Le PC doit rester allumé et connecté. Le démarrage automatique se produit à l’ouverture de la session Windows du foyer et ne lance aucun morceau. Les demandes signées d’Amazon transitent par un [tunnel Cloudflare de développement](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). Le mot de passe Qobuz reste dans Music Assistant. L’adresse du tunnel peut changer après une coupure. La reconnexion est automatique, mais Amazon peut mettre plusieurs minutes à utiliser la nouvelle adresse.

## Vérifications finales

Avant de laisser le système au foyer, vérifiez ces points dans l’ordre.

- [ ] **Tableau de bord** indique que Music Assistant est accessible, que Qobuz est connecté, que la sortie est disponible et que le relais Alexa est connecté.
- [ ] Dans **Lecteur Qobuz**, cherchez un album, puis cliquez sur **Écouter**. La file du PC est remplacée. Vérifiez que le son vient des bons haut-parleurs. Essayez pause, reprise et titre suivant.
- [ ] Fermez l’onglet du lecteur Web et vérifiez que le lecteur autonome fonctionne toujours.
- [ ] Dans **Console Alexa → Test → Alexa Simulator**, saisissez « ouvre studio maison ». Attendez « Studio Maison est prêt », puis saisissez « joue au salon le titre get lucky daft punk ». Vérifiez le titre et le son. L’outil de profilage de l’onglet Build ne diffuse aucune musique.
- [ ] Essayez « demande à studio maison de mettre la musique en pause au salon ». Le lecteur doit passer en pause. « Stop » seul ferme le dialogue.
- [ ] À la prochaine ouverture de session Windows, vérifiez dans **Diagnostic** que le démarrage est activé, attendez la connexion et relancez un titre sans ouvrir le lecteur Web.

Le statut **En ligne** ne suffit pas à confirmer le son. La version publiée a été vérifiée sur un profil de test isolé et sur un foyer déjà configuré. Le parcours complet sur un deuxième PC vierge, le microphone d’un Echo et les Phantom Ultimate restent à valider en situation réelle.

## Enceintes du foyer

**Le bouton Détecter de l’étape Audio liste les sorties Windows de ce PC.** Il ne recherche pas toutes les enceintes du réseau. Une enceinte n’apparaît ici que si Windows la présente comme une sortie DirectSound. Le relais du mode PC envoie les commandes à un seul lecteur Sendspin associé. « Salon » désigne ce PC. La cuisine et les transferts sont désactivés.

Vous pouvez tester une enceinte réseau directement dans Music Assistant.

1. Allumez-la et vérifiez qu’elle est sur le même réseau local que le serveur Music Assistant. Si vous avez deux Phantom destinées au salon, préparez la paire stéréo dans l’application Devialet.
2. Ouvrez **Music Assistant** depuis le tableau de bord, puis **Paramètres → Lecteurs → Prise en charge des lecteurs** (*Settings → Players → Player support*). Vérifiez la présence du protocole annoncé par l’enceinte. Ajoutez-le si nécessaire.
3. Consultez la liste des lecteurs dans Music Assistant. La découverte peut prendre environ une minute pour [AirPlay](https://www.music-assistant.io/player-support/airplay/) ou [Google Cast](https://www.music-assistant.io/player-support/google-cast/), et jusqu’à cinq minutes pour certains appareils [DLNA/UPnP](https://www.music-assistant.io/player-support/dlna/).
4. Sélectionnez l’enceinte dans Music Assistant, terminez son appairage si demandé, réduisez son volume et écoutez un titre dans une seule pièce à la fois. Si plusieurs protocoles présentent la même enceinte, retenez la destination qui fonctionne.

**Voir l’enceinte dans Music Assistant ne la sélectionne pas dans Studio Maison.** Pour le projet salon et cuisine, consultez le [protocole Phantom Ultimate](DEVIALET.md) et le [guide technique à deux zones](INSTALLATION.md#1-vérifier-la-musique-sans-alexa-ni-accès-entrant). L’assistant Web du dépôt prépare des réglages à partir d’identifiants saisis manuellement. Il ne déploie pas ces deux zones dans l’EXE.

## Réglages disponibles

| Besoin | Où intervenir dans la version 1.0 |
| --- | --- |
| Nom du foyer, démarrage Windows, marche et arrêt du relais | **Réglages** dans Studio Maison. Fermer la fenêtre laisse le relais actif. |
| Changer les haut-parleurs | **Réglages → Arrêter le relais → Modifier la sortie**. Choisissez la sortie, associez-la puis redémarrez le relais. |
| Changer de serveur ou de skill | Arrêtez le relais. Utilisez **Serveur et comptes → Configurer** ou **Identifiant de la skill Alexa → Changer de skill**. Une nouvelle association serveur demande de réassocier la sortie. |
| Volume du PC | Commandes du lecteur jusqu’à **5 %**. Ce plafond logiciel est fixe dans l’EXE. Le mélangeur Windows et les commandes physiques restent indépendants. |
| Compte et catalogue Qobuz, protocoles et lecteurs réseau | **Music Assistant**. Les réglages propres aux enceintes dépendent aussi du fabricant. |
| Paires stéréo, affectation salon et cuisine, plafonds par pièce | Hors du mode PC de l’EXE. Voir [Devialet](DEVIALET.md) et le [pilote à deux zones](INSTALLATION.md). |
| Adresse Cloudflare fixe, déploiement Lambda ou gestion de plusieurs logements depuis une même fenêtre | Aucun réglage intégré dans cette version. |

<details>
<summary>Voir l’écran Réglages avec des données de démonstration</summary>

![Réglages du foyer, du relais, du démarrage, de la sortie et de la skill](docs/reglages.png)

</details>

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| **Installer le serveur** reste grisé | Cliquez sur **Vérifier le PC** et corrigez le problème indiqué. Si le relais est déjà en marche, arrêtez-le avant de modifier le serveur. |
| La VM est introuvable | Vérifiez VirtualBox, la carte réseau en pont et le réseau domestique. Si la VM démarre encore, patientez puis cliquez sur **Détecter la VM**. |
| **Associer le serveur** échoue | Vérifiez l’adresse, le Skill ID, la connexion Qobuz et la présence d’un seul lecteur Web disponible. Revenez aux étapes 3 et 4. |
| La lecture est refusée à cause du volume | Vérifiez le volume du lecteur Sendspin dans Music Assistant. Ramenez-le à 5 % ou moins avant de réessayer. Baisser uniquement le volume de Windows ne suffit pas. |
| Le son sort au mauvais endroit ou reste muet | Vérifiez le lecteur, la sortie DirectSound associée, le volume Windows et le son de l’appareil. Après une longue pause, relancez un titre si le lecteur est au repos. |
| Alexa annonce « Launch Request » ou « Intent » | Vérifiez le mode Development, attendez la fin de la reconnexion, fermez le dialogue et rouvrez la skill. Consultez [le guide du relais](ALEXA-PC.md). |
| Le démarrage est géré par une autre copie | Désactivez-le depuis la copie d’origine avant de l’activer ici. Un seul PC doit gérer la destination d’une même skill. |

**Mise à jour** — Arrêtez le relais, quittez Studio Maison et ouvrez le nouvel EXE depuis un dossier extérieur à l’installation. Le programme conserve l’ancienne version lors du remplacement. Les données du foyer restent dans le profil Windows.

## Vérification et compilation pour le développement

Les commandes suivantes nécessitent le SDK .NET 10, Python 3.13 ou supérieur avec le lanceur Windows et npm. Ces outils de compilation ne sont pas requis chez les utilisateurs.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\verifier.ps1 -ComparerSources
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1 -TesterInterface
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\test-deploiement.ps1
~~~

Le build crée le fichier de distribution et son empreinte dans le dossier dist. Il assemble uniquement les fichiers autorisés et les dépendances épinglées. Le vérificateur utilise un profil temporaire isolé. L’option facultative **-VerifierFoyer** interroge aussi en lecture seule l’installation existante et effectue une recherche Qobuz. Les essais de création de VM, de première association et des commandes d’écriture restent distincts des vérifications sur un foyer déjà configuré.
