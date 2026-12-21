# Essais sur les Phantom Ultimate

**À réaliser sur place.** Commencez après avoir entendu un morceau Qobuz sur le PC via Music Assistant (MA). Gardez ce morceau comme référence. Une réponse d’Alexa ou un compteur qui avance ne suffisent pas à valider le son.

Dans StudioMaison.exe 1.0, **Audio → Détecter** liste les sorties du PC. Pour [chercher les enceintes sur le réseau](BUREAU.md#enceintes-du-foyer), ouvrez Music Assistant. Vous pouvez y tester la lecture dans chaque pièce avant tout déploiement à deux zones. L’affectation des lecteurs au salon et à la cuisine ci-dessous concerne le pilote Lambda.

## Préparer les deux pièces

1. Dans l’application Devialet, vérifiez que les [deux Ultimate 108 dB](https://www.devialet.com/fr-fr/phantom-speaker/phantom-ultimate-108db/phantom-ultimate-108db-opera-stereo/) forment une seule paire stéréo au salon. Si nécessaire, configurez-les individuellement puis associez-les dans les réglages de la pièce. Laissez [l’Ultimate 98 dB](https://www.devialet.com/fr-fr/phantom-speaker/phantom-ultimate-98db/phantom-ultimate-98db-light-pearl/) seule en cuisine.
2. Dans MA, choisissez une seule destination par pièce, sans grouper les pièces. Essayez AirPlay, puis Google Cast ou UPnP si nécessaire. Dans Home Assistant (HA), repérez les deux entités d’enceinte de [l’intégration MA](https://www.home-assistant.io/integrations/music_assistant/). Affectez la paire à `LECTEUR_SALON` et la 98 dB à `LECTEUR_CUISINE`. Écartez les doublons et le lecteur du PC.
3. **Avant chaque démarrage ou transfert**, vérifiez les deux volumes dans Devialet et MA. Partez du minimum et ajustez par petits pas jusqu’à un son à peine audible. Gardez la commande de coupure du son à portée de main. Les [limites de MA](https://www.music-assistant.io/settings/individual-player/) changent l’échelle du curseur. Le plafond de la skill ne protège pas les actions manuelles de HA.

Si une pièce inattendue joue, si le niveau augmente brusquement ou si le volume est inconnu, coupez le son et arrêtez l’essai. Vérifiez le routage et les réglages avant de reprendre. Réservez les essais de dépassement du plafond au simulateur.

## Vérifier d’abord sans Alexa

| Essai | Manipulation et critère de réussite |
| --- | --- |
| Pièces séparées | Lancez le morceau depuis MA au salon, puis arrêtez-le et recommencez en cuisine. Seule la pièce choisie joue. Dans HA, son état et son `volume_level` suivent la lecture et une légère baisse du volume. |
| Stéréo | Au salon, écoutez un extrait qui distingue gauche et droite, puis une voix centrée. Chaque canal arrive du bon côté. Au centre, la voix reste stable sans écho ni décrochage perceptible. Cette écoute ne mesure pas le décalage en millisecondes. |
| Commandes | Dans chaque pièce, essayez une courte pause, la reprise, le titre suivant et l’arrêt. Vérifiez à l’oreille le silence, la reprise du titre puis son changement. L’arrêt doit laisser les deux pièces silencieuses. |
| Aller et retour | Suivez le protocole ci-dessous. La file et l’ordre des titres sont conservés dans les deux sens. La pièce de départ se tait et seule la destination reprend, sans hausse soudaine du volume. |
| Réveil | Après la veille des enceintes, puis après un redémarrage normal du serveur, revérifiez les volumes et répétez lecture, transfert et arrêt. Notez tout réveil manuel nécessaire ou toute reprise spontanée. |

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
Salon → cuisine, position avant/après, interruption et file —
Cuisine → salon, position avant/après, interruption et file —
Après veille / après redémarrage —
Echo réel, phrase prononcée et effet entendu —
Anomalies et prochain contrôle —
```
