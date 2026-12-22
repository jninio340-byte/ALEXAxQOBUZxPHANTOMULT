# Essais sur les Phantom Ultimate

**À réaliser sur place.** Choisissez un morceau Qobuz que vous connaissez et gardez-le comme référence dans Music Assistant (MA). Une réponse d’Alexa, le bilan de l’application ou un compteur qui avance ne suffisent pas à valider le son.

Dans Studio Maison 1.5, **Audio → Détecter** liste les sorties Windows et [**Pièces**](BUREAU.md#enceintes-du-foyer) recense les lecteurs du serveur MA associé. Le salon et la cuisine sont ici deux exemples de pièces. Le fabricant, le protocole et les informations fournies par MA déterminent si une enceinte est utilisable. La compatibilité des Phantom Ultimate reste à confirmer par les essais ci-dessous.

## Préparer les deux pièces

1. Dans l’application Devialet, vérifiez que les [deux Ultimate 108 dB](https://www.devialet.com/fr-fr/phantom-speaker/phantom-ultimate-108db/phantom-ultimate-108db-opera-stereo/) forment une seule paire stéréo au salon. Si nécessaire, configurez-les individuellement puis associez-les dans les réglages de la pièce. Laissez [l’Ultimate 98 dB](https://www.devialet.com/fr-fr/phantom-speaker/phantom-ultimate-98db/phantom-ultimate-98db-light-pearl/) seule en cuisine.
2. Dans MA, choisissez une seule destination par pièce, sans grouper les pièces. Essayez AirPlay, puis Google Cast ou DLNA/UPnP si l’appareil le propose. Écartez les doublons liés aux différents protocoles. La paire stéréo doit apparaître comme un seul lecteur individuel. Si MA ne propose qu’un groupe pour le salon, vérifiez l’appairage dans Devialet et le protocole utilisé.
3. **Avant chaque démarrage ou transfert**, vérifiez les deux volumes dans Devialet et MA. Partez du minimum et ajustez par petits pas jusqu’à un son à peine audible. Gardez la commande de coupure du son à portée de main. Les [limites de MA](https://www.music-assistant.io/settings/individual-player/) changent l’échelle du curseur. Le plafond de Studio Maison ne limite pas les actions manuelles dans les autres applications.

Si une pièce inattendue joue, si le niveau augmente brusquement ou si le volume est inconnu, coupez le son et arrêtez l’essai. Vérifiez le routage et les réglages avant de reprendre. Réservez les essais de dépassement du plafond au simulateur.

## Vérifier d’abord sans Alexa

| Essai | Manipulation et critère de réussite |
| --- | --- |
| Pièces séparées | Lancez le morceau depuis MA au salon, puis arrêtez-le et recommencez en cuisine. Seule la pièce choisie joue. L’état et le volume du lecteur dans MA suivent la lecture et une légère baisse du niveau. |
| Stéréo | Au salon, écoutez un extrait qui distingue gauche et droite, puis une voix centrée. Chaque canal arrive du bon côté. Au centre, la voix reste stable sans écho ni décrochage perceptible. Cette écoute ne mesure pas le décalage en millisecondes. |
| Commandes | Dans chaque pièce, essayez une courte pause, la reprise, le titre suivant et l’arrêt. Vérifiez à l’oreille le silence, la reprise du titre puis son changement. L’arrêt doit laisser les deux pièces silencieuses. |
| Réveil | Après la veille des enceintes, puis après un redémarrage normal du serveur, revérifiez les volumes et répétez lecture et arrêt. Notez tout réveil manuel nécessaire ou toute reprise spontanée. |

## Affecter les enceintes dans Studio Maison

1. Après l’association du serveur, arrêtez le relais dans **Réglages** s’il fonctionne. Ouvrez **Pièces**. La liste des lecteurs se renouvelle toutes les 15 secondes. Utilisez **Actualiser les lecteurs** pour relancer la recherche immédiatement. En cas d’indisponibilité, vérifiez dans MA le protocole, l’appairage et le contrôle du volume.
2. Créez les pièces avec **Ajouter une pièce** ou [reprenez leurs noms dans Home Assistant](BUREAU.md#importer-les-pièces-de-home-assistant). Choisissez la paire 108 dB au **Salon** et la 98 dB en **Cuisine**. Réglez séparément les [plafonds](BUREAU.md#réglages-disponibles), puis cliquez sur **Enregistrer les pièces**. Le plafond proposé est de 5 % par pièce, réglable de 1 à 15 % sur une enceinte réseau. L’enregistrement ne baisse pas le volume en cours.
3. Sélectionnez les deux pièces dans [**Commandes Alexa**](BUREAU.md#commandes-alexa) et confirmez la synchronisation. Un modèle 1.3 ou 1.4 déjà synchronisé pour ces mêmes pièces et raccourcis reste utilisable. Lancez [**Tester les phrases**](BUREAU.md#tester-la-reconnaissance). Vérifiez les écarts avant de relancer le relais et d’effectuer les [vérifications finales](BUREAU.md#vérifications-finales). Dans **Lecteur Qobuz**, essayez chaque pièce séparément. Vérifiez que l’autre pièce reste silencieuse.
4. Depuis la [console Alexa](ALEXA-PC.md), ouvrez la skill puis essayez « Joue au salon le titre Get Lucky de Daft Punk ». Arrêtez la lecture au salon avant de tester « Joue dans la cuisine le titre Get Lucky de Daft Punk ». Répétez ensuite au microphone de l’Echo et notez séparément les résultats.

## Vérifier les commandes de lecture

1. Avec une seule pièce sélectionnée et à faible volume, essayez la sourdine dans [**Options de lecture**](BUREAU.md#commandes-de-lecture). Vérifiez que le son se coupe et que le compteur avance. Avant de rétablir le son, revérifiez le niveau dans MA et Devialet. Si le lecteur a ramené le volume à zéro, demandez un faible volume précis.
2. Lancez une file de plusieurs titres Qobuz. Vérifiez le titre annoncé, l’ajout d’un morceau à la file et le maintien de la lecture en cours. Essayez la lecture aléatoire et les deux modes de répétition, puis désactivez-les. Un ajout aux favoris dans MA peut aussi modifier la bibliothèque Qobuz. Choisissez un titre que vous souhaitez conserver.
3. Avec le relais automatique actif, demandez « arrête la musique au salon dans une minute ». Vérifiez l’arrêt sur place. Recommencez en annulant la minuterie avant son échéance et vérifiez que la lecture se poursuit. Ne comptez pas sur la minuterie en cas de veille, de changement de source ou d’arrêt du PC.
4. Depuis un Echo non associé, après une commande réussie dans une seule pièce, rouvrez la skill et essayez « titre suivant » sans nommer la pièce. Notez le lecteur qui réagit. Au moindre doute, nommez la pièce et revenez au test écrit.

## Vérifier les interactions avec les Echo

Utilisez un lecteur individuel par pièce et commencez à très faible volume. Désactivez d’abord **Écoute locale** et laissez la musique sur **Inchangé** dans **Conversation**. Testez chaque option séparément.

1. [Associez un Echo](BUREAU.md#associer-un-echo) au salon. Sur cet Echo, dites « Alexa, Studio Maison » puis « quel est le titre en cours ». Vérifiez que la réponse concerne le salon, même après une commande en cuisine. Nommez ensuite la cuisine explicitement pour vérifier qu’elle reste accessible.
2. Activez **Enchaîner les commandes** et enregistrez. Ouvrez la skill puis demandez le titre en cours et « titre suivant » pendant qu’Alexa écoute encore. Après expiration du dialogue, rouvrez la skill avant la commande suivante.
3. Dans [**Conversation**](BUREAU.md#conversation), sélectionnez **Pause**, le salon et **Reprise automatique**. Lancez une piste Qobuz. Ouvrez Studio Maison sur l’Echo du salon, terminez le dialogue et écoutez la reprise de la même piste après le délai choisi. Vérifiez que la cuisine ne réagit pas. Recommencez avec la musique déjà en pause, puis avec un arrêt volontaire pendant le dialogue. Dans ces deux cas, aucune reprise ne doit être entendue.
4. Essayez **Atténuer** au lieu de **Pause**. Vérifiez le niveau dans MA avant, pendant et après l’interaction. Pendant un second essai, baissez manuellement le volume. Le niveau précédent ne doit pas être rétabli à la place du réglage manuel.
5. Si vous avez créé un [raccourci](BUREAU.md#raccourcis), vérifiez la phrase dans la skill puis, si elle existe, la [routine du foyer](BUREAU.md#routines-personnelles) hors de la skill. Confirmez le suivi local seulement après avoir entendu le résultat sur la bonne sortie.
6. Avec l’accord des occupants, essayez séparément [**Écoute locale**](BUREAU.md#écoute-locale) sur le PC à portée de voix. Posez une question météo à Alexa. Notez si le PC entend le mot et si la durée de l’interruption convient. Coupez le micro avec **Échap**. Une nouvelle question météo ne doit plus interrompre la musique via le PC.
7. Si vous utilisez [**Alexa Smart Home**](BUREAU.md#alexa-smart-home), vérifiez l’écoute des scripts sur le PC. Lancez une piste à faible volume dans une seule pièce. Exécutez son script de pause dans Home Assistant puis recommencez depuis l’Echo avec le nom exact de la scène exposée. Vérifiez que la seconde pièce ne réagit pas. Répétez en inversant les pièces. Un test du modèle vocal ne contrôle pas ces scripts.

Revenez aux réglages souhaités pour le foyer. Pour les essais de transfert, laissez la musique sur **Inchangé** pendant le dialogue afin que la file de départ soit en lecture.

## Transférer la file avec Studio Maison

1. Préparez deux lecteurs allumés, indépendants et sous leurs plafonds. Dans MA, vérifiez que la cuisine est au repos et que sa file est vide. Avant de vider une file, conservez les titres que vous souhaitez garder.
2. Lancez un album Qobuz au salon. Notez le titre, la position et la piste suivante. Dans **Lecteur Qobuz**, sélectionnez uniquement le salon et utilisez **Options de lecture** pour transférer la file vers la cuisine. Évitez les commandes simultanées depuis d’autres appareils.
3. Vérifiez que le salon se tait et que la cuisine reprend la bonne file à son propre niveau. Notez toute interruption ou reprise au début. Si le résultat est incertain, contrôlez d’abord les deux lecteurs dans MA.
4. Après avoir vérifié que la destination est bien libre, essayez le retour à la voix dans la console, puis séparément avec l’Echo. Pour revenir au salon, dites « transfère la musique de la cuisine vers le salon ». Ce transfert déplace la file de la pièce de départ. La diffusion simultanée se teste séparément.

## Vérifier la diffusion simultanée

1. Dans l’EXE, ouvrez [**Lecteur Qobuz → Plusieurs pièces**](BUREAU.md#diffusion-dans-plusieurs-pièces). Sélectionnez uniquement les deux pièces testées. Assurez-vous que les deux lecteurs sont à faible volume et que leurs files peuvent être remplacées.
2. Lancez le morceau de référence en mode indépendant. Vérifiez à l’oreille qu’il joue dans les deux pièces. Depuis le passage entre les pièces, notez un éventuel décalage, puis vérifiez qu’il ne s’accentue pas. Le lancement rapproché de deux lectures indépendantes ne garantit pas la synchronisation. Le compte Qobuz ou le matériel peuvent limiter la diffusion.
3. Essayez la pause, la reprise et l’arrêt. Si une commande échoue sur une sortie, vérifiez l’état de chacune dans MA et arrêtez séparément la musique encore en cours. Revenez à une seule pièce avant les tests Alexa.
4. Pour essayer une **file commune**, créez dans **MA → Paramètres → Lecteurs → Ajouter un lecteur de groupe** un groupe permanent de type `universal_group` ou `sync_group` compatible avec vos lecteurs. Désactivez les membres dynamiques. Définissez pour seuls membres la paire du salon et le lecteur de la cuisine.
5. Dans l’EXE, sélectionnez exactement les mêmes pièces et cochez **File commune Music Assistant**. Répétez les essais de lecture et d’arrêt. Vérifiez la file de groupe dans MA et notez le décalage éventuel pour chaque protocole. Les plafonds restent individuels. L’EXE ne règle pas de volume global.
6. Pour l’essai vocal « joue partout le titre Get Lucky », vérifiez d’abord que **seuls** le salon et la cuisine sont synchronisés avec Alexa. « Partout » concerne toutes les pièces vocales du foyer et peut remplacer les files. Vérifiez le son de chaque enceinte, puis testez « arrête la musique partout ». Arrêtez manuellement les sorties qui jouent encore.

## Transfert de file avec Home Assistant et le pilote Lambda

Ce parcours facultatif concerne le déploiement technique distinct de l’EXE. Dans Home Assistant (HA), repérez les deux entités de [l’intégration MA](https://www.home-assistant.io/integrations/music_assistant/). Vérifiez leur état et leur attribut `volume_level`. Pour Lambda, affectez la paire à `LECTEUR_SALON` et la 98 dB à `LECTEUR_CUISINE`.

Pour l’aller, lancez un album Qobuz de plusieurs pistes au salon via MA. Notez le titre, la position et le titre suivant. La cuisine doit être libre, sans file à conserver. Utilisez [l’exemple du guide](INSTALLATION.md#1-vérifier-la-musique-sans-alexa-ni-accès-entrant) avec le salon en `source_player`, la cuisine en cible et `auto_play: true`. La [commande de transfert](https://www.home-assistant.io/actions/music_assistant.transfer_queue/) agit sur une file MA. Notez toute coupure, superposition ou reprise au début. Pour le retour, vérifiez que le salon est libre et inversez source et cible.

**Essai vocal distinct.** Une fois les contrôles locaux réussis et la skill liée, répétez le parcours avec [les phrases françaises](INSTALLATION.md#5-phrases-à-essayer). Pour arrêter, nommez la pièce, par exemple « Arrête la musique dans la cuisine ». Vérifiez le son avant de répéter une demande restée sans réponse.

## Fiche à copier hors du dépôt

Conservez une fiche par foyer et par protocole testé, sans identifiant de compte, adresse réseau ni jeton. Pour chaque ligne, indiquez **réussi**, **échec** ou **non testé** et décrivez l’écart éventuel.

```text
Date et version du projet —
Versions Devialet, MA et HA —
Protocole et niveaux retenus au salon / en cuisine —
Pièces séparées et stéréo —
Pause, reprise, suivant, arrêt par pièce —
Lecteur Qobuz de l’EXE, pièce et effet entendu —
Sourdine, retour du son, minuterie et annulation —
Ordre, répétition, titre en cours, ajout à la file et favoris —
Transfert Studio Maison, sens, position et file avant/après —
Lectures indépendantes, décalage audible et arrêt dans les deux pièces —
File commune, groupe testé, décalage audible et arrêt dans les deux pièces —
Profileur Amazon, phrases vérifiées et écarts —
Pièce implicite et commande « partout », lecteurs concernés —
Console Alexa, phrase saisie et effet entendu —
Transfert HA ou Lambda, salon → cuisine, position avant/après, interruption et file —
Transfert HA ou Lambda, cuisine → salon, position avant/après, interruption et file —
Après veille / après redémarrage —
Echo réel, phrase prononcée et effet entendu —
Echo associé, pièce implicite et pièce explicitement demandée —
Conversation enchaînée, raccourci et routine du foyer —
Script Home Assistant essayé localement, nom exposé à Alexa et pièce effectivement commandée —
Pause automatique, reprise, arrêt volontaire, atténuation et volume manuel —
Écoute locale du PC, durée utile et déclenchements manqués ou involontaires —
Anomalies et prochain contrôle —
```
