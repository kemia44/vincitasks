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

### Inventaire des secrets

gitleaks lancé sur tout l'historique (via Docker, `--redact`), bandit sur `app` et `wsgi.py` :

| Fichier et ligne | Règle | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` `STORAGE_SECRET_ACCESS_KEY` | gitleaks `generic-api-key`, bandit B105 | Vrai secret | Clé d'accès au stockage, longue et aléatoire, elle donne accès aux données |
| `app/config.py:8` `SECRET_KEY` | bandit B105 (non vue par gitleaks) | Vrai secret | Signe les sessions Flask : avec elle on peut forger une session |
| `app/config.py:9` `STORAGE_ACCESS_KEY_ID` | aucun des deux | Secret sensible non détecté | Seul il ne suffit pas, mais il identifie le compte et complète la clé secrète |

**Les deux outils trouvent-ils les mêmes choses ?** Non. gitleaks regarde la **valeur**
(formats connus, caractère aléatoire) dans **tout l'historique Git** : il rate
`SECRET_KEY` (valeur lisible, entropie trop faible) et la clé `AKIA…` (format AWS
inexact). Bandit regarde le **nom de la variable** (`secret`, `password`…) dans le **code
actuel** seulement. Les deux sont complémentaires, et même ensemble ils ratent un secret :
aucun outil ne remplace la vigilance en revue.

### Procédure de remédiation (si les secrets étaient réels)

1. **Révoquer d'abord, immédiatement** : désactiver les clés chez le fournisseur et
   générer une nouvelle `SECRET_KEY`. Retirer le secret du code ne le rend pas inutilisable :
   il est déjà public. La PSSI (R1) impose 24 h maximum.
2. **Remplacer** les valeurs en dur par des variables d'environnement, les nouvelles valeurs
   allant dans un gestionnaire de secrets (secrets d'environnement GitHub).
3. **Prévenir** le RSSI (incident de sécurité), le responsable du service de stockage et
   l'équipe ; le DPO si des données personnelles ont pu être lues (notification RGPD sous 72 h).
4. **Vérifier l'absence d'usage frauduleux** : journaux d'accès du fournisseur (ex.
   CloudTrail) depuis la date du commit, à la recherche d'IP, d'horaires ou de volumes
   inhabituels. Côté application, les sessions signées avec l'ancienne clé deviennent invalides.
5. **Réécrire l'historique Git ? Non, pas en priorité.**
   - *Avantage* : le secret disparaît de l'historique.
   - *Risques* : push forcé sur `main` (interdit par nos règles), copies locales et forks
     cassés, PR et références de commits perdues.
   - *Ce que ça ne résout pas* : le dépôt est public, le secret a pu être copié, forké ou
     mis en cache. **Seule la révocation protège.** Le secret révoqué est donc documenté
     dans `.gitleaksignore` plutôt que supprimé de l'historique.

### Externalisation des secrets

`app/config.py` lit désormais `SECRET_KEY`, `STORAGE_ACCESS_KEY_ID` et
`STORAGE_SECRET_ACCESS_KEY` avec `os.environ.get("NOM", "")`. `SECRET_KEY` est un secret
de l'environnement `production`, passé au job par `env:` puis au conteneur par
`-e SECRET_KEY` dans `scripts/deploy.sh` (et dans `rollback.yml`). Les tests passent toujours.

### gitleaks en CI et en pre-commit

**Le job échoue-t-il après le retrait des secrets ?** Sur la PR, non : le check est resté
vert, même avant l'ajout du `.gitleaksignore`. Sur une `pull_request`, gitleaks-action
n'analyse que **les commits de la PR**, pas le commit initial qui contient le secret. Sur
un push vers `main`, un lancement manuel ou planifié, il analyse **tout l'historique**
(`fetch-depth: 0`) et retrouve le secret : il a raison, ce secret a été public.
Le `.gitleaksignore` liste donc l'empreinte du secret révoqué, avec sa date de révocation :

```
# STORAGE_SECRET_ACCESS_KEY exposée dans le commit initial
# Révoquée le 2026-12-17, remplacée par une variable d'environnement
352052af8cd3bc358f5dc70e56c289d2b3240289:app/config.py:generic-api-key:10
```

Seule cette occurrence est ignorée : tout nouveau secret reste détecté.

![PR : gitleaks vert, fusion bloquée par ruff](docs/captures/j3-pr-gitleaks-vert.png)

Hook pre-commit (`gitleaks-docker`) : un commit contenant un faux jeton `ghp_…` est refusé.

![Commit refusé par le hook gitleaks](docs/captures/j3-pre-commit-refus.png)

Secret Protection et Push protection sont activés sur le dépôt.

![Secret protection](docs/captures/j3-secret-protection.png)

### Durcissement des workflows

| Mesure | Mise en œuvre |
|---|---|
| Moindre privilège | `permissions: {}` en tête des 4 workflows, droits ajoutés job par job (`contents: read`, `packages: write` pour l'image, `security-events: write` pour Semgrep, `contents: write` pour la release) |
| Jeton non conservé | `persist-credentials: false` sur tous les `actions/checkout` (aucun job ne pousse) |
| Épinglage par SHA | `actions/checkout@11d5960… # v4.4.0`, `actions/setup-python@a26af69… # v5.6.0`, `upload-sarif`, `trivy-action` et `upload-artifact` dans `security.yml` |
| Injection de script | Aucun `${{ github.event… }}` dans un `run:` ; les valeurs passent par `env:` |

### Dependabot

`.github/dependabot.yml` couvre `pip`, `github-actions` et `docker`, chaque semaine. Il a
ouvert 11 PR (Flask, gunicorn, requests, PyYAML, ruff, checkout,
upload-artifact, build-push-action, metadata-action, gitleaks-action, image Python 3.15).

![Configuration Dependabot](docs/captures/j3-dependabot-config.png)
![PR ouvertes par Dependabot](docs/captures/j3-dependabot-pr.png)

### Pipeline de sécurité

`security.yml` : déclenché sur push et PR vers `main`, chaque lundi à 6 h et à la demande.
Cinq jobs en parallèle :

| Job | Outil | Bloquant |
|---|---|---|
| Secrets (gitleaks) | gitleaks, historique complet | Oui |
| SAST (Semgrep) | `p/python` + `p/owasp-top-ten`, résultat SARIF envoyé dans Code scanning | Non (rapport) |
| SAST (Bandit) | `bandit -r app wsgi.py --severity-level medium` | Oui |
| SCA (pip-audit, Trivy) | `pip-audit -r requirements.txt`, Trivy `fs` HIGH/CRITICAL avec correctif | Oui |
| Image (Trivy, SBOM) | build, Trivy `image` (mêmes seuils), SBOM CycloneDX archivé 90 jours | Oui |

Les 4 jobs bloquants sont ajoutés aux checks obligatoires de `main`, en plus de ceux du jour 1.

![Checks obligatoires](docs/captures/j3-checks-obligatoires.png)

Sur le code d'origine, Bandit, SCA et Image échouent : la PR est bloquée.

![Fusion bloquée](docs/captures/j3-merge-bloque.png)

### Problèmes détectés

**Code (Bandit et Semgrep)**

| Outil | Règle | Fichier | Sévérité | Problème |
|---|---|---|---|---|
| Bandit / Semgrep | B608 / `tainted-sql-string` | `app/routes.py:71` | Moyenne / ERROR | Injection SQL : la saisie est concaténée dans la requête |
| Bandit / Semgrep | B506 / `avoid-pyyaml-load` | `app/routes.py:79` | Moyenne / ERROR | `yaml.load` avec `yaml.Loader` : exécution de code à l'import |
| Bandit / Semgrep | B104 / `avoid_app_run_with_bad_host` | `wsgi.py:6` | Moyenne / WARNING | Écoute sur `0.0.0.0` (et `debug=True` : console de débogage exposée) |
| Bandit | B105 | `app/config.py:8, 10` | Basse | Secrets en dur (déjà corrigé) |
| Semgrep | `github-actions-mutable-action-tag` (×9) | `cd.yml`, `ci.yml`, `rollback.yml`, `security.yml` | WARNING | Actions encore référencées par tag (`docker/*`, `gitleaks`, `upload-artifact`) |
| Semgrep | `dependabot-missing-cooldown` (×3) | `.github/dependabot.yml` | MEDIUM | Pas de délai avant de proposer une version tout juste publiée |

Semgrep confirme les trois failles de Bandit et voit en plus la configuration du pipeline.
Ses alertes de PR n'apparaissent dans Security › Code scanning qu'avec le filtre `pr:26`
(l'onglet affiche par défaut la branche `main`).

![Code scanning](docs/captures/j3-code-scanning.png)

**Dépendances (pip-audit)**

| Paquet | Version | CVE | Corrigé en |
|---|---|---|---|
| flask | 3.0.3 | CVE-2026-27205 | 3.1.3 |
| werkzeug | 3.0.3 | CVE-2024-49766, CVE-2024-49767, CVE-2025-66221, CVE-2026-21860, CVE-2026-27199, CVE-2026-102598 | 3.1.9 |
| jinja2 | 3.1.4 | CVE-2024-56201, CVE-2024-56326, CVE-2025-27516 | 3.1.6 |
| requests | 2.31.0 | CVE-2024-35195, CVE-2024-47081, CVE-2026-25645 | 2.33.0 |

**Image (Trivy, sévérité HIGH, correctif disponible)**

| Paquet Debian | CVE | Corrigé en |
|---|---|---|
| libc6, libc-bin | CVE-2026-136270 | 2.41-12+deb13u6 |
| openssl, libssl3t64, openssl-provider-legacy | CVE-2026-107494, CVE-2026-124709 | 3.5.10-1~deb13u1 |
| libzstd1 | CVE-2026-124851 | 1.5.7+dfsg-1+deb13u1 |
| passwd, login.defs | CVE-2026-150246 | 1:4.17.5-0+deb13u1 |

### Corrections et tests de non-régression

Méthode : tests écrits d'abord dans `tests/test_security.py` (commit séparé), échec
constaté, puis correction.

| Test | Ancien code | Correction |
|---|---|---|
| `?q=' OR '1'='1` ne renvoie aucune tâche | Toutes les tâches renvoyées (`LIKE '%' OR …`) | Requête paramétrée `LIKE ?` |
| YAML `!!python/object/apply:os.system` refusé (400) | Commande exécutée (`VULNERABLE` affiché), réponse 201 | `yaml.safe_load`, erreur YAML → 400, contenu attendu : liste de titres |
| `wsgi.py` sans `debug=True` ni `0.0.0.0` | Échec | `debug=False`, écoute sur `127.0.0.1` par défaut (gunicorn reste utilisé en production) |
| Recherche normale et import YAML valide | Passent | Passent toujours (pas de régression fonctionnelle) |

**Avant correction : 3 échecs, 2 succès.**

![Tests en échec](docs/captures/j3-tests-echec.png)

**Après correction : 13 tests passent** (5 de sécurité + 8 existants), ruff et Bandit ne
remontent plus rien.

```
13 passed in 0.60s
```

### Mise à jour des dépendances

`requirements.txt` : Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, gunicorn 27.0.1,
PyYAML 6.0.5, requests 2.34.2. Le `Dockerfile` applique `apt-get upgrade` dans l'image
finale pour les correctifs Debian publiés après l'image de base.

Résultat : `pip-audit` → *No known vulnerabilities found*, Trivy image → 0 vulnérabilité
HIGH/CRITICAL, 13 tests verts, `/health` répond dans le conteneur. Les 7 checks
obligatoires sont passés au vert et la PR #27 a été fusionnée.

La PR Dependabot « Python 3.15 » est reportée : la CI teste 3.11 et 3.12, un changement de
version de Python se planifie à part. Les montées de version majeures des actions
(checkout 7, upload-artifact 7…) seront traitées une par une.

### Exception documentée

Aucune vulnérabilité réelle ne reste sans correctif. `.trivyignore` contient donc une
exception **fictive** (`CVE-2026-99999`) pour démontrer le format : composant, sévérité,
justification, mesure compensatoire, validé par, date et expiration à 30 jours. Le suffixe
`exp:2027-01-17` fait expirer l'exception automatiquement : passé cette date, Trivy
signale de nouveau la faille et le pipeline échoue (R8 appliquée par l'outil).

### Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 Aucun secret, révocation sous 24 h | gitleaks (historique complet), hook pre-commit, Secret scanning + Push protection | `security.yml` › Secrets ; poste du développeur ; GitHub | Logs du job, refus du commit, alertes Secret scanning, `.gitleaksignore` daté | En PR, seuls les nouveaux commits sont analysés ; secrets à faible entropie ou mal formés non détectés ; le hook peut être contourné (`--no-verify`) ; la révocation sous 24 h reste manuelle |
| R2 Revue par une autre personne, approbation tracée | Ruleset `main` (PR obligatoire), environnement `production` avec approbateur | GitHub › Rulesets, Environments | Historique des PR, journal d'approbation des déploiements | **Partiellement couverte** : je travaille seul (0 approbation requise, auto-approbation possible). Proposition : 1 approbation minimum, *Prevent self-review* et CODEOWNERS en équipe |
| R3 Pas de vulnérabilité haute/critique corrigeable en production | pip-audit, Trivy `fs` et `image` (HIGH/CRITICAL, `ignore-unfixed`) bloquants, Dependabot | `security.yml` › SCA et Image ; scan planifié du lundi | Logs des jobs, PR Dependabot | Une CVE publiée après le déploiement n'est vue qu'au scan suivant (une semaine max) ; pip-audit ne gèle pas les dépendances transitives ; les vulnérabilités sans correctif ne bloquent pas |
| R4 Analyse de sécurité à chaque modification, moyenne et plus bloquante | Bandit (`--severity-level medium`) bloquant, Semgrep en rapport | `security.yml` › SAST, sur chaque PR et push | Logs Bandit, alertes SARIF dans Code scanning | Semgrep n'est pas bloquant (ses alertes moyennes sur les workflows restent ouvertes) ; une analyse statique ne voit pas les failles de logique métier |
| R5 Image minimale, non root, analysée avant publication | `python:3.12-slim`, `USER 10001`, Trivy image | `Dockerfile` ; `security.yml` › Image | Dockerfile versionné, logs Trivy | Le scan est dans `security.yml`, pas en préalable du job de publication de `cd.yml` : sur `main`, l'image peut être publiée en parallèle du scan. Proposition : scanner dans `cd.yml` avant le push. Image signée (cosign) non mise en place |
| R6 SBOM pour chaque version livrée | Trivy, format CycloneDX | `security.yml` › Image, artefact `sbom-cyclonedx` | Artefact téléchargeable | SBOM conservé 90 jours seulement et produit par `security.yml`, pas attaché à la release ni à l'image publiée. Proposition : le générer dans `cd.yml` et l'ajouter à la release |
| R7 Moindre privilège, secrets dans un coffre | `permissions: {}` + droits par job, `persist-credentials: false`, actions épinglées par SHA, secrets d'environnement GitHub | Les 4 workflows ; Settings › Environments | Fichiers de workflow versionnés, alertes Semgrep | Certaines actions encore épinglées par tag (9 alertes Semgrep) ; le secret d'environnement GitHub n'est pas un vrai coffre (pas de rotation automatique, pas d'audit fin) |
| R8 Dérogation justifiée, validée, 30 jours max | `.trivyignore` avec `exp:` ; `.gitleaksignore` | Lu par Trivy et gitleaks à chaque exécution | Fichiers versionnés, revus en PR | La validation « par le RSSI » n'est que déclarative (un commentaire) ; `.gitleaksignore` n'a pas d'expiration automatique |
| R9 Tests de sécurité dynamiques en recette | Aucun | — | — | **Non couverte.** Proposition : job DAST (OWASP ZAP baseline) après `deploy-recette`, bloquant avant `deploy-production` (prévu au jour 4) |
| R10 Journaux et preuves conservés 90 jours | Rétention GitHub Actions réglée à 90 jours (logs et artefacts), SBOM `retention-days: 90` | Settings › Actions ; `security.yml` | Réglage du dépôt, artefacts | 90 jours est un minimum exactement atteint : rien n'est archivé hors de GitHub, et la suppression d'un run efface sa preuve. Proposition : exporter les rapports (SARIF, SBOM) vers un stockage externe |

### Difficultés rencontrées

- Le venv n'était plus activé après le redémarrage de VS Code : `pip install` installait
  dans le Python global et `pytest` était introuvable.
- gitleaks en mode PR n'a pas signalé le secret historique : il faut une analyse complète
  pour le voir.
- Les alertes Semgrep n'apparaissaient pas dans Code scanning : elles étaient rattachées à
  la PR, pas à `main`.


## Jour 4 – DAST, non-régression, performance du pipeline
