# Essais sur les Phantom Ultimate

**À réaliser sur place.** Choisissez un morceau Qobuz que vous connaissez et gardez-le comme référence dans Music Assistant (MA). Une réponse d’Alexa, le bilan de l’application ou un compteur qui avance ne suffisent pas à valider le son.

Dans Studio Maison 1.1, **Audio → Détecter** liste les sorties Windows et [**Pièces**](BUREAU.md#enceintes-du-foyer) recense les lecteurs du serveur MA associé. Le fabricant, le protocole et les informations fournies par MA déterminent si une enceinte est utilisable. La compatibilité des Phantom Ultimate reste à confirmer par les essais ci-dessous.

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

## Affecter les enceintes dans Studio Maison 1.1

1. Après l’association du serveur, arrêtez le relais dans **Réglages** s’il fonctionne. Ouvrez **Pièces → Actualiser les lecteurs**. Consultez **Lecteurs à vérifier** si une enceinte est indisponible. Vérifiez dans MA son protocole, son appairage, son état et la disponibilité du réglage de volume.
2. Choisissez la paire 108 dB au **Salon** et la 98 dB en **Cuisine**. Réglez séparément les [plafonds](BUREAU.md#réglages-disponibles), puis cliquez sur **Enregistrer les pièces**. Le plafond proposé est de 5 % par pièce, réglable de 1 à 15 % sur une enceinte réseau. L’enregistrement ne baisse pas le volume en cours. Commencez au niveau le plus bas sur les deux appareils.
3. Relancez le relais et effectuez les [vérifications finales](BUREAU.md#vérifications-finales). Depuis **Lecteur Qobuz**, sélectionnez chaque pièce à tour de rôle. Répétez les essais de lecture et d’arrêt et vérifiez que l’autre pièce reste silencieuse.
4. Depuis la [console Alexa](ALEXA-PC.md), ouvrez la skill puis essayez « Joue au salon le titre Get Lucky de Daft Punk ». Arrêtez la lecture au salon avant de tester « Joue dans la cuisine le titre Get Lucky de Daft Punk ». Répétez ensuite au microphone de l’Echo et notez séparément les résultats.

## Transfert de file avec Home Assistant et le pilote Lambda

Ce test facultatif est réservé au déploiement technique. Studio Maison 1.1 refuse les transferts. Dans Home Assistant (HA), repérez les deux entités de [l’intégration MA](https://www.home-assistant.io/integrations/music_assistant/). Vérifiez leur état et leur attribut `volume_level`. Pour Lambda, affectez la paire à `LECTEUR_SALON` et la 98 dB à `LECTEUR_CUISINE`.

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
Console Alexa, phrase saisie et effet entendu —
Transfert HA ou Lambda, salon → cuisine, position avant/après, interruption et file —
Transfert HA ou Lambda, cuisine → salon, position avant/après, interruption et file —
Après veille / après redémarrage —
Echo réel, phrase prononcée et effet entendu —
Anomalies et prochain contrôle —
```
