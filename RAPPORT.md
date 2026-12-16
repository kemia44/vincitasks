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

### Pipeline CI

- Durée totale du job :
- Durée de `pip install` :
- Cause de l'échec dans les logs :
- Délai entre le push et la détection de l'échec :
- Pourquoi ce délai compte :

### Durée du pipeline avant / après cache

| Passage | `pip install` |
|---|---|
| Sans cache | |
| Cache, 1er passage | |
| Cache, 2e passage | |

### Checks obligatoires

### Difficultés rencontrées

- Ruleset pas actif au premier essai : push direct accepté, corrigé ensuite.
- Confusion entre commandes PowerShell et Git Bash.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
