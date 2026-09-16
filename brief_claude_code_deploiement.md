# Brief Claude Code : mettre en ligne le tableau de bord territorial MSSanté sur Netlify et créer le dépôt GitHub

## Contexte

Le dossier `~/Documents/Claude/Projects/MSS/dashboard-territorial` contient un tableau de bord statique terminé et testé (usage réel de la messagerie sécurisée de santé par département et par région). Il doit être en ligne ce soir pour le comité de coordination MSSanté du jeudi 17 septembre 2026, où les ARS (agences régionales de santé) et les GRADeS (groupements régionaux d'appui au développement de la e-santé) recevront le lien.

Structure du dossier :

```
dashboard-territorial/
  README.md                    mode d'emploi (régénération du JSON, déploiement)
  build_dashboard_data.py      script de consolidation des CSV BICOEUR en JSON
  brief_claude_code_deploiement.md   ce brief
  netlify.toml                 créé par « netlify init » (à vérifier, voir plus bas)
  .netlify/state.json          créé par « netlify init » (contient un siteId)
  site/
    index.html                 la page, CSS et JavaScript inclus, D3 chargé depuis cdnjs
    dashboard_data.json        données (environ 900 Ko)
    departements.geojson       contours des départements (environ 590 Ko)
    netlify.toml               en-têtes HTTP, publie la racine du dossier
```

Il n'y a rien à construire : pas de commande de build, pas de dépendances, le dossier `site/` se publie tel quel.

## Ce qui a été tenté et a échoué

`netlify init` a été exécuté depuis `dashboard-territorial` avec les réponses suivantes : pas de commande de build, dossier à publier `site`, création d'un `netlify.toml`. Puis `netlify deploy --prod --dir=site` a renvoyé `JSONHTTPError: Forbidden`. L'interface en ligne de commande Netlify est en version 26.1.0 (27.8.0 disponible). Le compte Netlify de l'utilisateur possède déjà plusieurs sites fonctionnels (mss-impact, monitoring-publication-bal-mss, standup-dns, entre autres), donc le compte lui-même n'est pas en cause.

Causes probables, à vérifier dans cet ordre : jeton d'authentification périmé ou lié à un ancien compte (`netlify status` le dira), site créé par `netlify init` dans une équipe où le compte n'a pas le droit de déployer, ou version trop ancienne de l'outil.

## Objectif

1. Un dépôt GitHub `mss-usage-territorial`, privé par défaut (les données sont agrégées mais internes et antérieures au comité ; passer en public seulement si l'utilisateur le demande), contenant l'intégralité du dossier `dashboard-territorial`.
2. Un site Netlify `mss-usage-territorial` (adresse `https://mss-usage-territorial.netlify.app`), publié depuis le dossier `site/`, en production, relié au dépôt GitHub pour que chaque `git push` sur `main` redéploie automatiquement.
3. L'adresse du site et celle du dépôt affichées à la fin, avec les trois liens de test ci-dessous ouverts et vérifiés.

## Étapes

### 1. Diagnostiquer et réparer l'accès Netlify

```
cd ~/Documents/Claude/Projects/MSS/dashboard-territorial
npm i -g netlify-cli
netlify status
```

Si `netlify status` n'affiche pas le compte attendu ou renvoie une erreur : `netlify logout` puis `netlify login` (une fenêtre de navigateur s'ouvre, l'utilisateur doit valider ; attendre sa confirmation). Vérifier ensuite que `netlify status` affiche bien l'équipe où se trouvent les sites existants (mss-impact, etc.).

Regarder le contenu de `.netlify/state.json`. Si le siteId qu'il contient correspond à un site que `netlify sites:list` ne montre pas, ou dont le nom ne convient pas, supprimer `.netlify/` et repartir proprement à l'étape 3.

### 2. Dépôt Git et GitHub

Le dossier n'est pas encore un dépôt Git. Vérifier que `gh auth status` fonctionne ; sinon `gh auth login` avec validation de l'utilisateur.

```
git init -b main
```

Créer un `.gitignore` contenant `.netlify/`, `.DS_Store`, `__pycache__/`, `*.pyc`.

Vérifier que `netlify.toml` à la racine (créé par `netlify init`) contient bien `publish = "site"` et aucune commande de build. S'il est absent ou incorrect, l'écrire :

```toml
[build]
  publish = "site"
```

Le fichier `site/netlify.toml` existe aussi ; il ne sert que si l'on publie depuis `site/` directement. Pour éviter toute ambiguïté, déplacer ses sections `[[headers]]` dans le `netlify.toml` de la racine (en gardant `publish = "site"`) et supprimer `site/netlify.toml`.

```
git add -A
git commit -m "Tableau de bord territorial usage réel MSSanté, version comité du 17 septembre 2026"
gh repo create mss-usage-territorial --private --source=. --remote=origin --push
```

### 3. Site Netlify et déploiement

Deux voies, la première étant préférable car elle donne le déploiement continu :

Voie A, site relié au dépôt : `netlify init` en choisissant « Create & configure a new project », l'équipe habituelle, le nom `mss-usage-territorial`, pas de commande de build, dossier `site`. Netlify détecte le dépôt GitHub et propose de le relier : accepter. Le premier déploiement se lance seul ; suivre avec `netlify watch` ou `netlify open:site`.

Voie B, si la liaison GitHub échoue : créer le site avec `netlify sites:create --name mss-usage-territorial`, le lier avec `netlify link --name mss-usage-territorial`, puis `netlify deploy --prod --dir=site`. Le déploiement continu pourra être ajouté ensuite dans l'interface Netlify (Site configuration, Build & deploy, Link repository).

Si le nom `mss-usage-territorial` est déjà pris, prendre `mss-usage-territorial-dns`.

### 4. Vérifier

Ouvrir (avec curl ou un navigateur) et confirmer un code 200 et un contenu correct :

* `https://mss-usage-territorial.netlify.app/` : la page affiche « 19,9 % » en gros chiffre (taux de pénétration sur inscrits, médecins), la carte de France et l'histogramme des régions.
* `https://mss-usage-territorial.netlify.app/dashboard_data.json` : renvoie du JSON (environ 900 Ko).
* `https://mss-usage-territorial.netlify.app/departements.geojson` : renvoie du JSON.
* `https://mss-usage-territorial.netlify.app/#/dept/74` : fiche Haute-Savoie, pénétration sur inscrits 48,6 %, usage des équipés 52,0 % (1 306 sur 2 510).

Si la page reste sur « Chargement des données BICOEUR… », c'est que les deux fichiers de données ne sont pas servis à côté de `index.html` : vérifier le dossier publié (`publish = "site"`).

### 5. Rendre compte

Afficher à la fin : l'adresse du site, l'adresse du dépôt, la commande à relancer pour une mise à jour (`git add -A && git commit -m "..." && git push`, ou `netlify deploy --prod --dir=site` en voie B), et tout écart par rapport à ce brief.

## Contraintes

* Ne modifier aucun fichier de `site/` (ni `index.html`, ni les données) ; le contenu est validé.
* Ne rien recalculer, ne pas régénérer le JSON.
* Ne pas installer de framework, de bundler ni de dépendance dans le dépôt.
* Demander confirmation à l'utilisateur avant toute étape qui ouvre une session (`netlify login`, `gh auth login`) ou qui crée une ressource facturée.
* Dépôt privé sauf instruction contraire.
* Répondre en français, sans tiret cadratin, en explicitant les acronymes entre parenthèses à leur première occurrence.
