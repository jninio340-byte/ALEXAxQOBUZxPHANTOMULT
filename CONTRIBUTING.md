# Utiliser deux PC et deux sessions Codex

GitHub conserve les fichiers envoyés par Git. Une conversation Codex, un fichier local non suivi ou un commit qui n’a pas été poussé restent indisponibles pour l’autre copie. **Avant de changer de PC, poussez la branche et notez son dernier commit.**

## Préparer chaque PC une seule fois

Installez Git et Python 3.11 ou plus récent. Ce dépôt public se lit sans connexion à GitHub. Pour publier avec `git push`, authentifiez Git sur le PC concerné. Codex peut aussi publier avec le connecteur GitHub si celui-ci a accès au dépôt en écriture. Les deux connexions sont indépendantes. Vérifiez l’adresse de publication de vos commits dans les réglages GitHub si vous souhaitez utiliser votre adresse privée `noreply`.

Si Codex a déjà ouvert le dépôt, commencez directement par `git status -sb` et `git remote get-url origin`. Sinon, dans un dossier de travail local, faites une copie indépendante sur chacun des deux PC.

```sh
git clone https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT.git
cd ALEXAxQOBUZxPHANTOMULT
git status -sb
python3 -B -m unittest discover -s pilote -v
```

Sous Windows, vous pouvez remplacer `python3` par `py -3`. Ouvrez dans Codex le dossier qui contient [AGENTS.md](AGENTS.md). Conservez le dossier Git hors de OneDrive, Dropbox ou d’un partage de fichiers synchronisé. Chaque PC a sa propre copie.

## Retrouver la version commune

Si vous avez déjà une copie, vérifiez `git status -sb` et `git remote get-url origin`. Si des fichiers ont changé, si des commits restent à envoyer ou si vous reprenez une branche en cours, conservez cette branche et suivez le cas 2 ci-dessous. Sur une copie propre du bon dépôt, utilisez les commandes suivantes pour retrouver `main`. Arrêtez-vous à la première erreur.

```sh
git fetch origin
git switch main
git pull --ff-only origin main
git status -sb
git log -1 --oneline
```

Comparez l’identifiant affiché au commit transmis. Si les deux PC ont avancé séparément, examinez les historiques avant de continuer. Le serveur audio et les comptes de streaming restent indépendants de cette mise à jour.

## Cas 1 • Deux tâches en parallèle

Utilisez une branche par tâche, avec un nom qui décrit le changement. Par exemple, le PC 1 travaille sur `feat/phrases-salon` et le PC 2 sur `test/transfert`. Confiez les modifications d’un même fichier à une seule session à la fois si possible.

Avant de commencer, vérifiez que `git status -sb` ne signale aucun travail local en attente. S’il en reste, terminez ou sauvegardez ce travail sur sa branche avant de changer de tâche.

```sh
git status -sb
git fetch origin --prune
git switch main
git pull --ff-only origin main
git switch -c feat/phrases-salon
```

Faites de même sur l’autre PC avec son propre nom de branche. Après les modifications, relisez le diff, ajoutez les fichiers concernés et mettez à jour le journal du README. L’exemple ci-dessous suppose une évolution des formulations et de leurs tests.

```sh
python3 -B -m unittest discover -s pilote -v
git status -sb
git diff
git add pilote/fr-FR.json pilote/test_pilote.py README.md
git diff --cached --check
git diff --cached
git commit -m "Ajouter les formulations de lecture au salon et leurs tests"
git push -u origin feat/phrases-salon
git rev-parse --short HEAD
```

Ouvrez une [pull request](https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/compare) vers `main` pour relire les changements et fusionner la tâche. Pour une tâche en cours, utilisez une pull request en brouillon. Une fois la première fusionnée, mettez l’autre branche à jour avec `git fetch origin` puis `git merge origin/main`. Relancez les tests avant de pousser le résultat. Si les deux branches ont ajouté une ligne au journal, conservez les deux entrées.

## Cas 2 • Reprendre la même tâche sur l’autre PC

Sur le PC 1, enregistrez puis poussez la branche même si le travail est en cours. Laissez une courte note dans la description de la pull request ou copiez-la dans la nouvelle session Codex. Évitez les données du foyer. Arrêtez les modifications de cette branche sur le PC 1 pendant la reprise.

> Branche `feat/phrases-salon` · Dernier commit à préciser · Travail terminé et tests effectués · Prochaine étape · Points à vérifier sur le matériel.

Sur le PC 2, depuis une copie propre, récupérez la branche indiquée et comparez le dernier commit avec la note.

```sh
git status -sb
git fetch origin --prune
git switch feat/phrases-salon
git pull --ff-only origin feat/phrases-salon
git log -1 --oneline
python3 -B -m unittest discover -s pilote -v
```

Si le dépôt a été ouvert dans un environnement qui ne récupère qu’une seule branche, `git fetch origin refs/heads/feat/phrases-salon:refs/remotes/origin/feat/phrases-salon` permet de télécharger explicitement la branche. Pour la première ouverture locale, utilisez alors `git switch -c feat/phrases-salon origin/feat/phrases-salon`.

Si Git refuse la mise à jour rapide, les deux copies ont peut-être évolué. Comparez les historiques avec `git log --oneline --graph --all -15`. Préservez les deux séries de changements et résolvez les différences avant toute publication. Un envoi forcé risquerait d’effacer le travail de l’autre PC.

## Demandes prêtes à utiliser dans Codex

**Pour démarrer sur le deuxième PC sans l’ancien chat**

> Ouvre le dépôt https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT sur ce PC. Réutilise la copie locale si elle existe. Vérifie son état et préserve tout travail local. Lis AGENTS.md et le journal du README. Récupère main en avance rapide uniquement, indique le dernier commit et lance les tests hors ligne. Résume la prochaine étape sans installer de logiciel.

**Pour reprendre une tâche**

> Lis AGENTS.md et le journal du README. Vérifie le dépôt, l’état de travail et le dernier commit distant de ma branche. Reprends la tâche indiquée dans la note de passage. Préserve les changements locaux et indique-moi toute divergence.

**Pour passer la main**

> Relis le diff, mets à jour le journal du README et lance les tests hors ligne. Enregistre uniquement les fichiers liés à la tâche et pousse la branche sur GitHub. Donne-moi son nom, le dernier commit distant vérifié, les tests effectués et la prochaine étape.

## Ce qui reste privé

Les identifiants Qobuz, les jetons Home Assistant, les clés AWS, les adresses réelles des foyers et les journaux bruts restent hors du dépôt. Le fichier [.gitignore](.gitignore) couvre les cas courants. Relisez aussi le contenu des archives et les captures d’écran. Si un secret est déjà publié, révoquez-le dès que possible.
