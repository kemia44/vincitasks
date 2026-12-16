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

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
