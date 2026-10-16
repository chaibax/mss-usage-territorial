# Tableau de bord territorial de l'usage réel MSSanté

Site statique, sans backend, en un seul dossier. Trois écrans navigables par adresse partageable :
`#/` (France), `#/region/ARA` (région), `#/dept/74` (département). La profession et le mode d'exercice
se transmettent dans l'adresse : `#/dept/74?p=Infirmier&m=liberal`, l'indicateur de référence avec `i=usage`
(équipés actifs), le signal d'activité avec `s=connexion`, le couloir avec `c=hopital`
(valeurs : `ville`, `hopital`, `pharma`, `bio`, `ms`, `nc`), la maille de la carte de France avec `g=region`,
le type de boîte avec `b=org` (en lecture par couloir seulement) ; sans paramètre, une adresse ouvre sur les médecins, tous modes,
signal émetteurs, taux de pénétration sur inscrits.

## Contenu du dossier

| Fichier | Rôle |
|---|---|
| `index.html` | Page unique, CSS et JavaScript inclus. Ne lit que la structure du JSON, jamais des valeurs codées en dur. |
| `dashboard_data.json` | Jeu de données consolidé produit par `build_dashboard_data.py` (seule source de vérité). |
| `departements.geojson` | Contours simplifiés des 96 départements de métropole (dépôt public gregoiredavid/france-geojson) et des cinq départements d'outre-mer, ajoutés depuis le même dépôt et simplifiés. |
| `netlify.toml` | Configuration de déploiement minimale. |

La bibliothèque D3 (version 7.9.0) est chargée depuis cdnjs en version épinglée. Aucun stockage navigateur.

## Régénérer le JSON à réception des données corrigées

1. Déposer les fichiers livrés par BICOEUR (`T1_1.csv`, `T1_2.csv`, `T2_1.csv`, `T2_2.csv`, `T3_1.csv`, `T3_2.csv`, `T3_3.csv`, `T4.csv`, séparateur point-virgule, UTF-8) dans un dossier.
2. Dans `build_dashboard_data.py`, ajuster la constante `SRC` (dossier des CSV) et le chemin de sortie `out`.
3. Lancer `python3 build_dashboard_data.py` (nécessite pandas). Le script affiche les totaux de contrôle : nombre de départements, BAL territorialisées, blocs FLXREF et NR.
4. Copier le `dashboard_data.json` produit dans ce dossier, à la place de l'ancien.

Rien d'autre n'a à changer : la ligne d'information sur les boîtes non territorialisées, le taux de couverture
en pied de page et le bandeau de limites sont calculés ou lus depuis le JSON (`meta.limites`, `non_territorialise`).
Si le bloc FLXREF disparaît après correction, la ligne d'information disparaît d'elle-même.

## Déployer

Avec l'interface en ligne de commande Netlify :

```
netlify deploy --prod --dir=site
```

ou, depuis ce dossier, `netlify deploy --prod --dir=.`. Le dossier peut aussi être déposé tel quel par glisser-déposer
dans l'interface Netlify, ou versionné dans un dépôt Git relié à Netlify (le `netlify.toml` publie la racine).

## Repères d'interface

Un bandeau « bêta » rappelle en haut de page que le tableau de bord est en construction. Les lectures proposées ne
félicitent jamais un territoire : au-dessus de la médiane, la formule est « consolider et poursuivre l'effort », la
médiane étant un repère entre territoires et non un objectif atteint. Chaque écran se
termine par un index « Aller à un territoire », régions en titres cliquables et départements en pastilles, pour que la
lecture régionale reste accessible depuis n'importe quelle page.

## Vérifications rapides après redéploiement

* `#/dept/74`, médecins tous modes : usage des équipés, équipement et pénétration sur inscrits s'affichent avec leurs effectifs.
* `#/region/ARA` : l'usage des équipés de la région est la somme des effectifs de ses départements, jamais une moyenne de taux.
* `#/` : la ligne « boîtes non rattachées à un département » reflète les effectifs du JSON.

## Règles de lecture intégrées

* Indicateur de référence : le taux de pénétration sur inscrits (émetteurs rapportés aux inscrits au RPPS), lu comme la
  part de marché de la messagerie. Le bouton « Équipés actifs » bascule sur l'usage des équipés (émetteurs rapportés aux
  détenteurs d'une boîte). Quand la pénétration n'est pas disponible (mode libéraux ou salariés, profession sans
  dénominateur territorialisé), la page bascule d'elle-même sur l'usage des équipés et le dit.

* Signal d'activité : « Émetteurs » (par défaut) compte comme actif celui qui a émis au moins un message ; « Connexion »
  compte comme active la boîte qui a émis ou dont la dernière connexion est postérieure au 1er février 2026, relèves
  automatiques comprises (`bal_actives_plafond`). La connexion n'étant connue qu'à la boîte, ce signal met en avant la part
  des boîtes personnelles actives (chiffre principal, carte, histogramme des régions, tuile principale des fiches) et
  désactive le choix pénétration ou équipés actifs. Il reste disponible par mode d'exercice et pour toutes les professions.
  Le diagnostic « où porter les efforts » et la matrice restent calculés sur les émetteurs.

* Lecture par profession **ou** par couloir, jamais les deux : un seul sélecteur « Lecture », avec un groupe par
  profession (lecture au praticien) et un groupe par couloir (lecture à la boîte). Les couloirs n'étant pas ventilés par
  profession dans la livraison, le croisement n'existe pas ; le sélecteur l'empêche au lieu de le laisser croire. En
  lecture par couloir, les sélecteurs d'indicateur et de mode d'exercice sont désactivés, la matrice « où porter les
  efforts » et le tableau des six professions disparaissent de la fiche département, et le tableau par département de la
  fiche région passe en colonnes de couloir. Le bouton « ? » de la barre ouvre la fenêtre d'aide « Ce qu'est un couloir »,
  dont la table de couverture est calculée à l'exécution (`helpHTML`).

* Type de boîte : en lecture par couloir, un commutateur « Boîtes » choisit les boîtes personnelles (par défaut) ou les
  boîtes organisationnelles, c'est à dire les boîtes de service, de secrétariat ou de pôle. Il pilote le chiffre
  principal, la carte, le classement des régions, les tuiles, la lecture proposée et le tableau par département. Le
  couloir hôpital concentre 56,5 % du parc organisationnel territorialisé et ces boîtes émettent davantage que les
  personnelles du même couloir, d'où l'intérêt de la bascule. Une boîte organisationnelle n'a pas de titulaire : aucun
  dénombrement de praticiens n'est possible derrière.

* Filtre couloir : le couloir est celui de la structure de rattachement de la boîte dans l'annuaire, pas la profession
  de son titulaire. Quand un couloir est choisi, le chiffre principal, la carte, le classement des régions et les tuiles
  passent sur la part des boîtes personnelles de ce couloir qui sont actives (émission, ou émission ou connexion selon le
  signal), sur le seul parc territorialisé et toutes professions confondues. L'équipement et la pénétration ne sont pas
  calculables sur cette maille, faute de dénombrement des praticiens par couloir. Les sélecteurs de profession et de mode
  continuent de piloter le diagnostic, les tableaux et le reste de la page. Le regroupement des libellés livrés est la
  constante `COULOIR_GROUPES` dans `index.html`.

* Cartes : la carte de France se lit au département ou à la région (commutateur « Maille »). En maille régionale, les
  départements sont colorés par la valeur de leur région, les frontières régionales sont déduites du fond départemental
  en ne gardant que les segments non partagés entre deux départements d'une même région (`regionOutline`), et les classes
  de couleur sont calculées sur les régions. La fiche région porte une carte zoomée sur ses départements, aux classes de
  la carte nationale pour rester comparable.

* Masquage sous dix individus (praticiens détenteurs ou boîtes) : la cellule affiche « < 10 » et aucun taux n'est calculé.
* Les agrégats région et France additionnent les effectifs avant de diviser.
* Le diagnostic « où porter les efforts » utilise la médiane des départements de métropole, calculée à l'exécution.
* Lorsque le dénominateur d'une profession ne porte pas de département d'inscription pour au moins 90 % des inscrits
  (cas des infirmiers, des pharmaciens et des sages-femmes dans la livraison du 15 septembre 2026), l'équipement et la
  pénétration ne sont pas calculés par territoire et la lecture se limite à l'usage des équipés. Ce seuil est la
  constante `SEUIL_COUVERTURE` dans `index.html`.
