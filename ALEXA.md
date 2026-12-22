# Vérifier les commandes françaises dans la console Alexa

**Pour lancer réellement la musique**, suivez le [guide du relais Windows](ALEXA-PC.md). Le profileur de l’onglet Build vérifie les intentions sans agir sur les lecteurs. L’onglet Test envoie la commande au service configuré. Avec le relais PC actif, « stop » a répondu « À bientôt » et a laissé la musique en cours.

## Installer ou réparer la skill

Studio Maison 1.5 utilise une **skill personnelle en développement**, avec le compte développeur Amazon du foyer. Le téléchargement de l’EXE ne publie rien sur le Store.

1. Dans **Installation → Alexa**, cliquez sur **Connexion Amazon**. Validez dans le navigateur et dans la fenêtre Amazon, sans lier AWS. Arrêtez le relais s’il est actif.
2. Cliquez sur **Installer la skill** et confirmez. L’application recherche le brouillon Studio Maison du compte avant de demander sa [création chez Amazon](https://developer.amazon.com/en-US/docs/alexa/smapi/skill-operations.html). Elle compile les commandes françaises. Si l’[activation de développement](https://developer.amazon.com/en-US/docs/alexa/smapi/skill-enablement.html) nécessite un point d’entrée, elle se poursuit au premier démarrage du relais.
3. En cas d’échec, utilisez [**Gestion Alexa → Vérifier Alexa**](BUREAU.md#gestion-alexa). Contrôlez le compte et l’état du brouillon avant toute nouvelle demande. Une création interrompue peut déjà avoir abouti chez Amazon. En présence de plusieurs organisations ou de skills homonymes, vérifiez le compte dans la console. L’EXE ne choisit pas un brouillon ambigu à votre place.
4. Si Amazon exige la création dans la console, ouvrez **Configuration manuelle → Retrouver ma skill**. En l’absence confirmée de brouillon, utilisez **Créer une skill**, puis choisissez **Studio Maison**, **French (FR)**, **Music & Audio**, **Custom**, **Provision your own**, **Start from Scratch**. Revenez dans l’EXE, retrouvez la skill ou saisissez son identifiant et cliquez sur **Configurer et compiler**.

Pour une installation reconnue, utilisez **Réparer la skill** avec le relais arrêté. **Désactiver la skill** conserve le brouillon et les réglages. Le retrait des scripts Home Assistant ou des routines du téléphone reste une opération distincte.

## Commandes Alexa de Studio Maison

Dans Studio Maison 1.5 pour Windows, enregistrez d’abord les [pièces du foyer](BUREAU.md#enceintes-du-foyer). Arrêtez le relais. Si vous voulez des [raccourcis](BUREAU.md#raccourcis), préparez-les maintenant. Ouvrez [**Commandes Alexa**](BUREAU.md#commandes-alexa), cochez de **1 à 20 pièces**, puis cliquez sur **Synchroniser la sélection**. Confirmez l’envoi du modèle français à la skill de développement du foyer. Les noms cochés et les phrases de leurs raccourcis sont transmis à Amazon. Les autres pièces restent disponibles dans le lecteur Windows.

**Si la version 1.3 ou 1.4 était déjà synchronisée**, vous pouvez conserver son modèle tant que les pièces vocales et leurs raccourcis sont inchangés. Avec une version plus ancienne, synchronisez la sélection. Recommencez après tout changement de nom, de sélection ou de raccourci. Le [générateur Windows](pilote/modele_pieces.py) et son [lexique français](pilote/lexique_pc.py) distinguent notamment l’arrêt de la musique, la sourdine et la reprise. Le fichier `fr-FR.json` seul ne contient pas les nouvelles commandes. Ne le recopiez pas par-dessus le modèle synchronisé.

### Tester sans musique, puis confirmer le son

1. Si Amazon attend le point d’entrée pour activer les tests, démarrez d’abord le relais. Après confirmation de la compilation, utilisez [**Tester les phrases**](BUREAU.md#tester-la-reconnaissance). L’EXE compare le modèle du foyer au brouillon Amazon, vérifie le décodage local et soumet un échantillon de phrases écrites au [profileur Amazon](https://developer.amazon.com/en-US/docs/alexa/smapi/utterance-profiler-api.html). Le micro et les enceintes ne sont pas sollicités.
2. Si le test signale une différence, cliquez sur **Voir les écarts**. Une confusion peut changer l’action, la pièce ou la valeur demandée. Un refus indique que la demande n’a pas produit de commande exploitable. Si une série est interrompue, les phrases restantes sont à tester. Un résultat favorable ne couvre pas toutes les formulations possibles.
3. Pour vérifier manuellement une variante, ouvrez **Build → Evaluate Model → Utterance Profiler**. Saisissez par exemple « joue au bureau le titre la bohème » sans le nom de la skill. Vérifiez la pièce et le titre identifiés. Pour comparer une sourdine et un arrêt, essayez « coupe le son au salon » et « arrête la musique au salon ». Ne passez à l’écoute qu’après avoir vérifié que la bonne action est sélectionnée.
4. Vérifiez que le relais est en ligne, réglez le lecteur à faible volume, puis ouvrez **Test → Alexa Simulator**. Saisissez « studio maison », puis une phrase de **Voir les exemples**. Sur un Echo, dites « Alexa, Studio Maison » et attendez la réponse avant de prononcer la commande. Vérifiez le son dans la bonne pièce.

### Vérifier la conversation et les raccourcis

1. Dans [**Conversation**](BUREAU.md#conversation), activez **Enchaîner les commandes** et enregistrez. Ouvrez Studio Maison puis essayez « quel est le titre en cours au salon » et, tant qu’Alexa écoute, « titre suivant ». Après [expiration de la session](https://developer.amazon.com/en-US/docs/alexa/custom-skills/manage-skill-session-and-session-attributes.html), rouvrez la skill. Les commandes courtes fonctionnent dans une session de la skill.
2. Pour tester une phrase fixe, ouvrez **Raccourcis → Nouveau raccourci**. Choisissez une expression distincte comme « ambiance jazz », sans « Alexa » ni « Studio Maison », puis l’action, la pièce et le réglage voulu. Enregistrez et synchronisez la pièce concernée. Vérifiez l’expression dans le profileur, puis ouvrez la skill et dites le raccourci.
3. Vérifiez les [associations entre Echo et pièces](BUREAU.md#associer-un-echo) sur les appareils physiques. Avec la même demande sans pièce, contrôlez la sortie de chaque Echo. Nommez ensuite une autre pièce pour vérifier qu’elle reste prioritaire.
4. Testez la [pause ou la réduction du volume](ALEXA-PC.md#pendant-une-interaction) pendant l’ouverture de Studio Maison. Une question adressée à un autre service n’envoie aucun événement de réveil à la skill. La [détection locale facultative](BUREAU.md#écoute-locale) utilise le micro du PC et se teste sur place, avec l’accord des occupants. Le profileur ne permet pas de vérifier une prise de son, une routine personnelle, une association physique ou une reprise audible.

Consultez les [commandes de lecture](ALEXA-PC.md#commandes-de-lecture) pour distinguer la pièce de l’Echo, la dernière pièce utilisée, le transfert et la diffusion dans toutes les pièces vocales.

### Déclencher une commande fixe hors de la skill

Amazon a [retiré Alexa Routines Kit le 13 mai 2026](https://developer.amazon.com/en-US/docs/alexa/ask-overviews/deprecated-features.html). Le parcours [**Raccourcis → Préparer une routine**](BUREAU.md#routines-personnelles) prépare la phrase et l’action à recopier dans l’application Alexa. Créez ou modifiez la routine sur le téléphone. Testez-la avant de cliquer sur **Marquer comme configurée** dans l’EXE. Le suivi est local. **Retirer le suivi** ne supprime rien chez Amazon.

Pour exposer un script comme scène, utilisez [**Alexa Smart Home**](BUREAU.md#alexa-smart-home) puis terminez la liaison des comptes et la découverte dans Alexa. Ce parcours n’ajoute pas d’intentions au modèle vocal français. Testez séparément chaque scène sur l’Echo prévu.

**Le reste de cette page décrit le modèle historique salon et cuisine.** Les 182 exemples du kit concernent ce modèle et son pilote Lambda. Les résultats ci-dessous ont été obtenus avant la version 1.3. Utilisez une skill de test distincte pour les essais manuels ci-dessous afin de conserver le modèle du foyer.

## Résultats du 21 décembre 2026

La skill de développement **Studio Maison** a été testée dans la console Amazon en français de France. Pour reprendre sur le deuxième PC avec le même compte développeur, ouvrez la skill existante. Créez une autre skill uniquement pour un déploiement distinct. N’importez pas le modèle dans une skill d’un autre projet.

Le premier passage dans **Utterance Profiler** a donné 172 correspondances sur les 172 exemples générés à partir du modèle. Sur dix demandes supplémentaires, six correspondaient aux attentes. Voici les quatre écarts qui ont motivé les corrections.

| Énoncé de contrôle | Intention initiale | Après correction |
| --- | --- | --- |
| Peux-tu mettre la musique du salon en pause | `AMAZON.FallbackIntent` | `PauseSalon` |
| Continue la lecture dans la cuisine | `TransfererCuisine` | `ReprendreCuisine` |
| Fais passer la musique de la cuisine au salon | `ArreterSalon` | `TransfererSalon` |
| Je voudrais écouter au salon l’artiste Lila Orme | `AMAZON.FallbackIntent` | `ArtisteSalon`, recherche « lila orme » |

Après ajout des variantes pour les deux pièces et de `AMAZON.NavigateHomeIntent`, demandé par la console, la compilation a abouti sans erreur ni avertissement. Les **182 exemples** ont donné les intentions et les paramètres attendus, dont 62 recherches, 18 volumes et 102 commandes sans paramètre. Les 172 réponses précédentes sont restées identiques. Les dix demandes de contrôle ont aussi réussi. Cinq figurent désormais mot pour mot dans le corpus testé, donc ces séries se recoupent. Cette mesure ne donne pas un taux de réussite sur des phrases libres ou au microphone.

Dans **Test → Alexa Simulator**, « ouvre studio maison » a ouvert la session. Le [service de démonstration d’Amazon](https://developer.amazon.com/en-US/docs/alexa/custom-skills/create-custom-skill-from-quick-start-template.html) a renvoyé les intentions de reprise, transfert, pause, artiste, volume et arrêt ciblé en cuisine. Le profileur identifie « stop » seul comme `AMAZON.StopIntent`, mais le simulateur a signalé deux erreurs de communication sur deux essais. « Quitte » n’a donné aucune intention dans le profileur. Pour arrêter la musique, nommez la pièce. Refaire le test de fermeture après raccordement du relais.

Les essais ont utilisé du texte. Le mode **Test** a ensuite été remis sur **Off**. Le service de démonstration n’est pas relié au foyer. Aucun relais AWS ni accès distant n’a été déployé pour ces essais.

## Préparer le kit sur le PC

À la racine du dépôt, lancez cette commande avec Python 3.11 ou plus récent. Sous macOS ou Linux, remplacez `py -3` par `python3`.

```powershell
py -3 -B pilote/alexa_console.py
```

Le programme affiche le chemin d’un nouveau dossier sous `%LOCALAPPDATA%\StudioMaison\Alexa` sur Windows, ou `~/.local/share/StudioMaison/Alexa` sur les autres systèmes. Chaque exécution conserve les essais précédents. Aucun compte n’est nécessaire pour produire ce kit. Les colonnes d’observation de `tests.csv` sont vides au départ.

## Tester le texte sans déclencher de lecture

1. Dans la [console développeur Alexa](https://developer.amazon.com/alexa/console/ask), créez une skill **Custom**, en **French (FR)**, avec **Provision your own**. Utilisez une skill de développement dédiée pour préserver les réglages des autres foyers.
2. Dans **Build → Custom → JSON Editor**, collez le contenu de `fr-FR.json`. Enregistrez avec **Save**, lancez **Build skill** ou **Build Model** puis attendez la fin de la compilation. [Guide Amazon du modèle d’interaction](https://developer.amazon.com/en-US/docs/alexa/custom-skills/create-the-interaction-model-for-your-skill.html).
3. Ouvrez **Build → Evaluate Model → Utterance Profiler**. Selon le [guide Amazon du profileur](https://developer.amazon.com/en-US/docs/alexa/custom-skills/test-utterances-and-improve-your-interaction-model.html), ce test interprète le texte sans appeler le service de la skill. Il peut donc être effectué avant la création de la fonction Lambda et avant la liaison du compte Home Assistant.
4. Ouvrez `tests.csv` en UTF-8 avec le séparateur point-virgule. Les 26 premières phrases couvrent chacune une commande. Les suivantes complètent les 182 formulations du modèle. Copiez une phrase à la fois, sans « Alexa » ni « studio maison », puis cliquez sur **Submit**.

| Phrase à coller | Intention attendue | Champ | Valeur |
| --- | --- | --- | --- |
| joue au salon l'artiste lila orme | `ArtisteSalon` | `recherche` | `lila orme` |
| règle le volume de la cuisine à cinq pour cent | `VolumeCuisine` | `niveau` | `5` |
| transfère la musique dans la cuisine | `TransfererCuisine` | | |

5. Pour chaque essai, reportez dans les trois dernières colonnes l’intention **sélectionnée** par Amazon, le nom du champ et la valeur obtenue. Conservez les cases de champ et de valeur vides pour une commande sans paramètre. Si aucune intention n’est sélectionnée, inscrivez `aucune` dans **Intention observée**. Laissez les trois cases vides uniquement pour les phrases non testées. Ne copiez aucun journal de compte.
6. Enregistrez dans le même format CSV. Depuis la racine du dépôt, remplacez le chemin d’exemple et lancez le bilan.

```powershell
py -3 -B pilote/alexa_console.py --bilan "C:\chemin\vers\tests.csv"
```

Le bilan indique séparément les résultats conformes, les écarts et les observations manquantes. La comparaison tolère les majuscules dans les valeurs recherchées. Elle tient compte des accents, du nom exact de l’intention et du champ. Les numéros de ligne incluent l’en-tête du CSV. Le code de sortie vaut `0` pour un relevé complet et conforme, `1` pour un écart ou des observations manquantes, `2` pour un fichier inexploitable. Si le modèle évolue, regénérez le kit et reprenez les tests sur la nouvelle version.

Ces résultats concernent les phrases écrites et les observations saisies. Pour vérifier la généralisation, essayez aussi des variantes libres comme « Peux-tu mettre la musique du salon en pause ? ». Notez séparément les intentions inattendues avant d’enrichir le modèle.

## Automatiser les essais de texte avec ASK CLI

Amazon a [retiré NLU Evaluation et son API](https://developer.amazon.com/en-US/docs/alexa/ask-overviews/deprecated-features.html). Le CSV est un relevé local. Pour éviter la saisie manuelle, le script sait interroger l’[API Utterance Profiler](https://developer.amazon.com/en-US/docs/alexa/smapi/utterance-profiler-api.html) au moyen de la [commande officielle `ask smapi profile-nlu`](https://developer.amazon.com/en-US/docs/alexa/smapi/ask-cli-command-reference.html#profile-nlu). Chaque phrase fait l’objet d’une requête indépendante sur le modèle de développement `fr-FR`, sans déclencher de fonction Lambda.

Après compilation du modèle, utilisez cette option uniquement si **ASK CLI est installé et son profil par défaut déjà authentifié** sur le bon compte développeur. Remplacez l’identifiant fictif par celui de la skill concernée. Laissez ASK gérer ses autorisations. Aucun jeton ni mot de passe n’est à saisir dans le script.

Sur Windows, le programme cherche d’abord `ask` dans le PATH, puis l’installation privée ci-dessous. Sur un autre PC, si le CLI manque et que Node.js est présent, ces commandes PowerShell installent le [CLI d’Amazon](https://github.com/alexa/ask-cli) dans le profil Windows et ouvrent sa configuration. Le test du modèle seul ne nécessite pas de déploiement AWS. Vérifiez le compte développeur avant toute autorisation.

```powershell
$outils = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\outils'
npm.cmd install --prefix "$outils" --save-exact --ignore-scripts ask-cli@2.30.7
& "$outils\node_modules\.bin\ask.cmd" configure
```

Une fois le profil configuré, exécutez le test depuis la racine du dépôt.

```powershell
py -3 -B pilote/alexa_console.py --profiler amzn1.ask.skill.EXEMPLE
```

Cette commande envoie à Amazon les 26 premières phrases fictives du modèle local, soit une par commande. Pour tester les 182 phrases, ajoutez `--toutes` à la commande. Cette seconde exécution reprend les essais depuis le début. Les commandes de préparation et de bilan sans `--profiler` restent hors ligne.

Chaque exécution crée un nouveau `tests.csv` hors du dépôt. Le script relève uniquement l’intention sélectionnée, le champ et sa valeur. En cas d’erreur d’ASK CLI ou de réponse inexploitable, il cesse les envois et conserve les observations déjà obtenues. En cas de limitation du service, attendez avant de relancer. Avec `--profiler`, le code de sortie concerne la série demandée. Pour les 26 premières phrases conformes, il vaut `0` et le compte rendu indique encore 156 phrases sans observation. Le bilan séparé avec `--bilan` vérifie toujours la totalité du corpus.

## Passer aux essais vocaux

La reconnaissance au microphone demande un essai distinct. L’onglet **Test** de la console et les appareils Echo peuvent appeler le service et agir sur de vraies enceintes. Gardez le volume bas et vérifiez la destination. Le [guide Amazon des essais](https://developer.amazon.com/en-US/blogs/alexa/alexa-skills-kit/2021/12/how-to-test-your-alexa-skills-on-developer-console) décrit le simulateur vocal et les essais sur appareil.

Pour le pilote Lambda à deux zones, consultez les sections 3 et 4 de [l’installation technique](INSTALLATION.md#3-préparer-laccès-sécurisé-de-ce-foyer). Le fichier `lambda.zip` contient uniquement `lambda_function.py` à la racine, selon les [instructions AWS pour Python](https://docs.aws.amazon.com/fr_fr/lambda/latest/dg/python-package.html). Le gestionnaire est `lambda_function.lambda_handler`. Configurez le déclencheur et les variables propres à ce foyer dans AWS. Le kit ne déploie rien et ne contient aucun identifiant du foyer. Le [relais Windows](ALEXA-PC.md) fonctionne sans Lambda.
