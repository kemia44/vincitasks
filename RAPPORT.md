# Rapport de TP – CI/CD M1

Nom(s) : LOLLIA Kemia
Dépôt : https://github.com/kemia44/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection de `main`

Ruleset actif sur la branche par défaut (`main`).

| Règle | Risque couvert |
|---|---|
| Restrict deletions | Empêche de supprimer `main` et son historique. |
| Block force pushes | Empêche de réécrire l'historique publié. |
| Require a pull request (0 approbation) | Tout changement passe par une PR tracée, jamais en direct. |
| Dismiss stale approvals | Un nouveau commit annule l'approbation : il doit être relu. |
| Require conversation resolution | Une remarque de relecture ne peut pas être ignorée. |
| Bypass list vide | Personne ne peut contourner les règles, pas même l'admin. |
| Require status checks to pass | Une PR dont le lint ou les tests échouent ne peut pas être fusionnée. |
| Require branches to be up to date | Les checks doivent passer sur le code à jour avec `main`, pas sur une version dépassée. |

**Travail seul :** 0 approbation obligatoire, car GitHub interdit d'approuver sa propre PR.
La relecture est faite par un camarade en commentaire. Require review from Code Owners
n'est pas activée pour la même raison.

### Preuve du refus de push direct

![Push direct sur main refusé](docs/captures/etape4-push-refuse.png)

Au premier essai, le ruleset n'était pas actif et le push est passé. Le commit a été
annulé avec `git revert` via une PR (#1), sans push forcé.

### PR « priorité »

PR #2 : champ `priorite` (`basse` / `normale` / `haute`, `normale` par défaut), valeur
invalide refusée en 400, 2 tests ajoutés (8 tests au vert).
Commits : `feat: ajout du champ priorite`, `test: priorite par defaut et priorite invalide`.

### Pipeline CI (PR #4)

Workflow `.github/workflows/ci.yml` :

- 2 jobs : `Lint (ruff)` puis `Tests`, qui dépend du lint (`needs: lint`) ;
- matrice Python 3.11 et 3.12 ;
- permissions minimales (`contents: read`) ;
- rapport JUnit archivé avec `upload-artifact`, même en cas d'échec (`if: always()`) ;
- cache pip, badge dans le README, et `concurrency` qui annule une exécution dépassée.

**Premier pipeline :** job de 11 s au total, dont 3 s pour `pip install`.

![Durée totale du job](docs/captures/etape8-duree-job.png)
![Durée de pip install](docs/captures/etape8-duree-pip.png)

### Échec volontaire d'un test

Ligne des logs qui donne la cause :

```
FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
```

![Échec de pytest dans la CI](docs/captures/etape9-echec-pytest.png)

**Délai entre le push et l'échec connu :** moins d'une minute.

**Pourquoi c'est important :** plus le retour est rapide, plus l'erreur est corrigée tôt,
quand le développeur a encore le contexte en tête. Un pipeline lent pousse à enchaîner
d'autres changements ou à contourner la CI.

### Durée de `pip install` avant / après cache (Python 3.12)

| Passage | `pip install` |
|---|---|
| Sans cache | 3 s |
| Cache, 1er passage | 3 s (cache vide, rempli en fin de job) |
| Cache, 2e passage | 1 s (cache restauré) |

Le gain est faible en valeur absolue, car le projet a peu de dépendances. Mais le temps
d'installation est divisé par 3, et le gain augmente avec le nombre de dépendances.

### Checks obligatoires

Les 3 checks sont exigés avant toute fusion dans `main` :

![Checks obligatoires dans le ruleset](docs/captures/etape12-checks-obligatoires.png)

Le commit de test cassé (`7649396`) n'a passé que 1 check sur 3 :

![Historique des checks](docs/captures/etape12-historique-checks.png)

PR avec un test cassé : la fusion est bloquée tant que les checks requis échouent.
(Le job Python 3.11 est annulé automatiquement dès que le job 3.12 échoue : c'est le
comportement `fail-fast` par défaut de la matrice.)

![Bouton Merge grisé](docs/captures/etape12-merge-grise.png)

### Difficultés rencontrées

- Ruleset pas actif au premier essai : push direct accepté, corrigé ensuite.
- Confusion entre commandes PowerShell et Git Bash.
- Ruleset ciblant toutes les branches : pushes refusés sur les branches de travail.
  Corrigé en limitant la cible à la branche par défaut.
- Étapes `pip install` et `ruff` effacées par erreur dans le job lint : le job restait
  vert sans rien vérifier. Leçon : un check vert ne prouve rien sans relire ce qu'il exécute.

## Jour 2 – Build, versionnement et déploiement continu

### Image Docker

`Dockerfile` multi-stage sur `python:3.12-slim` : l'étape `build` installe les dépendances
dans `/install`, l'image finale ne copie que ce résultat. L'application tourne avec
gunicorn sur le port 8000, sous un utilisateur non root (UID 10001), avec un `HEALTHCHECK`
sur `/health`. La version est passée au build (`APP_VERSION`) et la base SQLite est
écrite dans `/tmp`. Le `.dockerignore` exclut `.git`, `.venv`, `tests`, `*.db`, etc.

Test en local : la version attendue répond et l'utilisateur n'est pas root.

![Test de l'image en local](docs/captures/j2-test-local.png)

| Image de base | Taille |
|---|---|
| `python:3.12-slim` | 196 Mo |
| `python:3.12` (complète) | 1,64 Go |

L'image slim est environ 8 fois plus légère : téléchargement et déploiement plus rapides,
et moins de paquets inutiles donc moins de failles potentielles.

![Comparaison des tailles](docs/captures/j2-tailles-images.png)

### Publication sur GHCR

Workflow `cd.yml`, déclenché sur `main` et sur les tags `v*.*.*`. Le job `image` a
uniquement `contents: read` et `packages: write`, se connecte avec `GITHUB_TOKEN` (aucun
secret en clair), calcule les tags `sha-xxxxxxx` et `1.0.0`, et utilise le cache de build
GitHub (`type=gha`).

**Digest de l'image 1.0.0 :**
`sha256:55c9657fd73b3c62ef5c03428e7cab420e377c0ed2a1da154eca831da0c2595e`

**Tag ou digest :** un tag (`1.0.0`, `sha-xxxxxxx`) est une étiquette lisible mais
modifiable, qu'on peut réattribuer à une autre image. Un digest est l'empreinte du
contenu de l'image : il est immuable et désigne toujours exactement la même image, c'est
pourquoi on déploie par digest.

### Environnements et déploiement continu

| Environnement | Protection |
|---|---|
| `recette` | Aucune approbation. Seuls `main` et les tags `v*` peuvent y déployer. |
| `production` | Approbation obligatoire, contournement par les administrateurs désactivé. Seuls `main` et les tags `v*` peuvent y déployer. |

**Travail seul :** je suis l'approbateur de la production et *Prevent self-review* n'est
pas activé. Chaque mise en production reste une décision explicite et tracée, mais en
binôme une autre personne devrait valider.

![Environnement production](docs/captures/j2-environnement-production.png)

Chaîne : `image` → `deploy-recette` → `deploy-production`. Les jobs de déploiement n'ont
que `packages: read` (et `contents: read` pour récupérer les scripts). Ils déploient
l'image **par digest**, puis le test de fumée vérifie que `/health` renvoie la version
attendue.

Attente d'approbation avant la production :

![Attente d'approbation](docs/captures/j2-attente-approbation.png)

Résumé écrit en fin de déploiement :

![Résumé du déploiement](docs/captures/j2-resume-deploiement.png)

### Release v1.1.0

Le job `release` ne tourne que sur les tags, après la production, et il est le seul à
avoir `contents: write`.

![Pipeline complet de la v1.1.0](docs/captures/j2-pipeline-release.png)

**Pourquoi une version mineure :** la v1.1.0 ajoute une fonctionnalité (le champ
`priorite`) rétrocompatible : le champ est facultatif, vaut `normale` par défaut, et les
anciens appels à l'API fonctionnent sans changement. Ce n'est ni un correctif (1.0.1), ni
une rupture de compatibilité (2.0.0).

### Retour arrière

Workflow `rollback.yml` lancé à la main avec une version. Il passe par l'approbation de
la production, échoue clairement si l'image n'existe pas, puis déploie et lance le test de
fumée avec la version demandée.

**Exercice d'incident (retour de la 1.1.0 à la 1.0.0) :**

| Étape | Heure |
|---|---|
| Décision | 18h45 |
| Lancement du workflow | 18h45:51 |
| Approbation | 18h46:28 |
| Test de fumée réussi | 18h46:40 |

**Temps de restauration : environ 2 minutes.** L'exécution technique ne dure que 12 s :
le reste est du temps humain (lancer le workflow, puis approuver).

![Rollback réussi](docs/captures/j2-rollback.png)

**Deux idées pour le réduire :**

1. **Rollback automatique** : si le test de fumée échoue après une mise en production, le
   pipeline redéploie automatiquement la version précédente.
2. **Retour arrière simplifié** : revenir à une version déjà validée est peu risqué. On
   peut permettre à une astreinte de le lancer sans attendre d'approbation, ou le
   déclencher depuis une alerte de supervision.

### Difficultés rencontrées

- Tag `v1.1.0` créé sans `git pull` préalable : il pointait sur un commit sans le job
  `release`. Tag supprimé puis recréé sur le bon commit.
- L'exécution CD de l'ancien tag est restée en attente et a bloqué l'environnement
  `recette`. Leçon : annuler les exécutions obsolètes avant de recréer un tag.


## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
