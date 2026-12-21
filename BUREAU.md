# Studio Maison pour Windows

[Télécharger StudioMaison.exe](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/latest/download/StudioMaison.exe) · [Empreinte SHA-256](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/releases/latest/download/StudioMaison.exe.sha256)

## Ce que vous emportez

Copiez uniquement **StudioMaison.exe** sur le PC du foyer. Ouvrez-le et choisissez **Installer et ouvrir**. Retrouvez ensuite **Studio Maison** dans le menu Démarrer. La première ouverture installe l’application dans le profil Windows. Le programme conserve les accès et les données de chaque PC séparément des fichiers distribués.

Prévoyez Windows 10 ou 11 x64 avec .NET Framework 4.8, un réseau domestique de confiance et Internet. Pour installer le serveur, il faut la virtualisation activée, au moins 8 Go de RAM et 8 Go libres, idéalement 35 Go ou plus à terme. Prévoyez un abonnement Qobuz permettant la lecture et un compte Amazon développeur pour Alexa.

Python, Node.js, les outils Alexa, Sendspin et Cloudflared sont inclus. La création du serveur télécharge VirtualBox si nécessaire et l’image officielle de Home Assistant OS. L’installation de VirtualBox peut demander les droits administrateur et interrompre brièvement le réseau. Acceptez les demandes Windows uniquement pour l’installation attendue.

## Première installation

![Configuration d’un nouveau foyer](docs/installation.png)

| Écran | Manipulation |
| --- | --- |
| 1. Foyer | Choisissez un nom court, sans adresse personnelle. Ce nom identifie le foyer dans l’application Windows. |
| 2. Serveur | Vérifiez le PC. Si plusieurs cartes sont proposées, choisissez le réseau domestique et cliquez sur **Installer le serveur**. Attendez la détection. Le premier démarrage de Home Assistant peut prendre 20 minutes. |
| 3. Qobuz | Créez le compte propriétaire sur la page locale de Home Assistant. Depuis l’application, ouvrez **Ajouter l’intégration** et terminez l’installation de Music Assistant. Choisissez l’expérience complète. Ajoutez Qobuz dans les sources musicales et activez un seul lecteur Web. Gardez cet onglet ouvert pour la première association. |
| 4. Alexa | Utilisez **Connexion Amazon**. Dans l’outil officiel ASK CLI, confirmez votre connexion puis répondez non à la proposition de lier AWS. Utilisez **Retrouver ma skill**, ou **Créer une skill** pour un nouveau foyer. |
| 5. Audio | Cliquez sur **Associer le serveur**, validez dans le navigateur, puis sélectionnez les haut-parleurs réels du PC et cliquez sur **Associer cette sortie**. |
| 6. Démarrage | Activez le démarrage automatique, puis démarrez le relais. Attendez le statut **En ligne**. La propagation d’une nouvelle adresse du tunnel chez Amazon peut demander plusieurs minutes. |

Pour créer la skill, suivez le lien vers la console Amazon et utilisez **Studio Maison**, **French (FR)**, **Music & Audio**, **Custom**, **Provision your own**, **Start from Scratch**. Revenez dans l’application, retrouvez la skill ou indiquez son identifiant, puis cliquez sur **Configurer et compiler**. Seul un brouillon de démonstration reconnu peut recevoir le modèle. Si la console impose une intervention, le [guide Alexa](ALEXA.md) décrit les vérifications et l’import manuel. Ne publiez pas la skill sur le store pour cet usage personnel.

Une fois le lecteur autonome associé, Chrome peut être fermé. Ce parcours utilise la VM du kit sur le PC audio. L’adresse d’un autre serveur peut servir à ouvrir son interface. La reprise automatique complète suppose la VM du kit.

## Écouter et piloter

- **Tableau de bord** affiche le titre, la sortie, le volume et l’état des services. Les commandes agissent sur le lecteur associé à ce PC.
- **Lecteur Qobuz** permet de choisir une catégorie, rechercher, puis écouter le résultat voulu. Cette opération remplace la file de lecture. En cas de longue pause, le lecteur peut passer au repos. Lancez une nouvelle recherche pour repartir.
- **Réglages** permet de renommer le foyer, d’arrêter le relais, de modifier la sortie ou la skill et de régler le démarrage avec Windows. Arrêtez le relais avant de changer une association. Si le démarrage appartient déjà à une autre copie du projet, utilisez cette copie pour le désactiver avant de passer à l’application.
- **Diagnostic** vérifie le PC et les services. Le lecteur est limité à 5 % pour les commandes du projet. Vérifiez aussi le niveau sonore de Windows.
- **Console Alexa** ouvre le simulateur Amazon. Dans Test, choisissez Development et French (FR). Saisissez « ouvre studio maison », puis « joue au salon le titre get lucky daft punk ». Le salon correspond au PC. La cuisine et les transferts restent bloqués en mode PC.

## Un foyer par installation

L’exécutable est commun. Chaque foyer dispose de son propre PC, de ses propres comptes et de sa propre skill de développement. Le relais utilise un tunnel HTTPS Cloudflare de développement. Les requêtes Alexa transitent par ce service, les mots de passe Qobuz restent dans Music Assistant. Ne copiez jamais le dossier de données ni la machine virtuelle d’un foyer sur un autre PC.

Fermer l’application laisse le relais et la lecture en cours. Pour arrêter la connexion, utilisez **Réglages → Arrêter le relais**. Pour une mise à jour, arrêtez le relais, quittez Studio Maison et ouvrez le nouvel EXE depuis un dossier extérieur à l’installation. Le programme conserve l’ancienne version lors du remplacement. Les autorisations du profil Windows et la VM restent séparées.

Le programme ne porte pas de signature d’éditeur. Téléchargez-le depuis le dépôt du projet et comparez son empreinte avec celle de la version publiée si nécessaire. Respectez les politiques de sécurité de votre PC.

## Vérification et compilation pour le développement

Les commandes suivantes nécessitent le SDK .NET 10, Python 3.13 ou supérieur avec le lanceur Windows et npm. Ces outils de compilation ne sont pas requis chez les utilisateurs.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\verifier.ps1 -ComparerSources
powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\build.ps1 -TesterInterface
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\test-deploiement.ps1
~~~

Le build crée le fichier de distribution et son empreinte dans le dossier dist. Il assemble uniquement les fichiers autorisés et les dépendances épinglées. Le vérificateur utilise un profil temporaire isolé. L’option facultative **-VerifierFoyer** interroge aussi en lecture seule l’installation existante et effectue une recherche Qobuz. Les essais de création de VM, de première association et des commandes d’écriture restent distincts des vérifications sur un foyer déjà configuré.
