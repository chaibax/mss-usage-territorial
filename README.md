# Tableau de bord territorial de l'usage réel MSSanté

Site statique, sans backend, en un seul dossier. Trois écrans navigables par adresse partageable :
`#/` (France), `#/region/ARA` (région), `#/dept/74` (département). La profession et le mode d'exercice
se transmettent dans l'adresse : `#/dept/74?p=Infirmier&m=liberal`, l'indicateur de référence avec `i=usage`
(équipés actifs), le signal d'activité avec `s=connexion`, le couloir avec `c=hopital`
(valeurs : `ville`, `hopital`, `pharma`, `bio`, `ms`, `nc`), la maille de la carte de France avec `g=region`,
le type de boîte avec `b=org` (en lecture par couloir seulement) ; sans paramètre, une adresse ouvre sur toutes professions, tous modes,
signal émetteurs, couverture en émetteurs, dernière fenêtre.

Depuis la livraison n°4 (ANS, BICOEUR, reçue le 14/12/2026), le site suit l'usage **par fenêtre de deux mois** depuis
janvier 2026 (paramètre `f=2026M08` dans l'adresse, défaut : dernière fenêtre) et donne le **détail par établissement
de santé** du couloir Hôpital. Routes supplémentaires : `#/etab/<cle_structure>` (fiche établissement) et `#/methode`
(méthode et limites). Sur l'accueil, `k=` choisit l'indicateur de la carte (`emission`, `activite`, `evol`, `mortes`).

L'accueil a deux vues : par professionnel (défaut) et par établissement de santé (`#/?vue=etablissements`, avec `f=` et
`type=`). `sec=etablissements` ouvre une fiche région ou département sur la section « Établissements à cibler en
priorité » ; `#/methode?sec=observatoire` ouvre la section sur les écarts avec l'observatoire de la e-santé.

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `site/index.html` | Page unique, CSS et JavaScript inclus. Ne calcule que des taux à partir des effectifs des JSON. |
| `site/data/*.json` | Données produites par `scripts/build_data.py` (seule source de vérité). |
| `site/data/etablissements/<REGION>.json` | Détail par établissement, chargé à la demande (fiches région, département, établissement). |
| `site/data/etablissements/index.json` | Index léger de la recherche nationale : `cle_structure` → nom, département, FINESS, type (EG ou EJ), région. |
| `site/dsfr/` | Extrait du Système de design de l'État 1.15.4 : feuille de style, police Marianne, icônes. Produit par `scripts/build_dsfr.sh`, ne pas modifier à la main. |
| `site/departements.geojson` | Contours des départements (métropole et cinq DROM). |
| `scripts/build_data.py` | Lit les CSV d'une livraison, contrôle, agrège et écrit les JSON. |
| `scripts/build_dsfr.sh` | Assemble `site/dsfr/` depuis le paquet npm `@gouvfr/dsfr`. |
| `scripts/test_acceptance.py` | Contrôles d'acceptation (livraison n°4 et brief du 22/12/2026), vérifiés sur les JSON. |
| `config.json` | Paramètres : seuil et critère du top 10 « usage », seuil de la phrase de lecture des établissements (`seuil_inactives_phrase_lecture`), règles de qualité de la mesure, source, date de livraison. |

D3 7.9.0 est chargé depuis cdnjs en version épinglée. Aucun stockage navigateur.

## Régénérer les données à chaque livraison

1. Déposer les fichiers livrés dans un dossier : `T1`, `T1N`, `T1I`, `T2`, `T3`, `T4`, `T5`, `E1`, `E2`, `E3`, `Q1`, `Q3`,
   `Q4` (obligatoires), `Q2`, `E4`, `D` (facultatifs, peuvent être vides) et le contrôle de volume Excel dont le nom
   contient `Controle_de_volumes`. Les noms peuvent porter un préfixe (`7198352f-E1.csv`) : chaque fichier est repéré
   par son suffixe exact.
2. Mettre à jour `date_livraison` dans `config.json`.
3. Lancer (Python 3, pandas, openpyxl) :

   ```
   python3 scripts/build_data.py --csv-dir <dossier> --out site/data
   ```

   Le script s'arrête (code de sortie non nul) si un fichier obligatoire manque ou si un contrôle de cohérence échoue :
   totaux de BAL personnelles identiques entre T1, T1N, T1I, T3, T4, Q3, Q4 et le contrôle 0.7 pour chaque fenêtre,
   total des BAL et BAL actives conformes au contrôle 0.7, E1 = T4 couloir Hôpital, E3 = inactives E1 au point zéro.
4. Pour la livraison n°4 seulement : `python3 scripts/test_acceptance.py site/data` (41 contrôles d’acceptation, dont vue établissement, messages par type de BAL, BAL inactives qui reçoivent, Q1 mensuel).

Les nouvelles fenêtres (2026M11, 2026M12…) et les lignes E3 postérieures au point zéro sont prises en compte sans
modifier le site : la dernière fenêtre, le point zéro et la fenêtre de E1 sont lus dans `meta.json`.

## Déployer

Le site est servi par Coolify (image nginx statique, dossier `site/`, rien à construire) : https://mss-usage.fabricae.fr.
L'application de production est épinglée sur une branche et un commit : pousser une branche ne la modifie pas. Toujours
montrer d'abord une prévisualisation, puis passer en production après validation du commanditaire.

## Repères d'interface

- Habillage : composants, couleurs et typographie du DSFR par ses variables ; le CSS de `site/index.html` ne porte que ce que le DSFR ne fournit pas (graphiques, carte, tableaux denses, barre de filtres). Pas de bloc-marque de l'État. Thème sombre selon le réglage du système, impression toujours en clair.
- Navigation : recherche globale dans l'en-tête (régions, départements, établissements) ; sommaire collant sur les fiches, construit d'après les titres marqués `data-cible="clé|libellé"` ; changer un filtre ne fait pas perdre sa place dans la page.
- Établissements d'une fiche : un sélecteur affiche une liste à la fois (annuaire, usage, tous) ; l'impression contient les deux premières.

- Une adresse est dite « inactive » (ni envoi ni connexion connue sur la fenêtre). Les colonnes et clés de données gardent leur nom d'origine (`pub_sans_signe_de_vie`…). La note sur l'observatoire est écrite une seule fois, dans la constante `NOTE_OBS` de `site/index.html`.
- Vue par établissement : taux, parc et courbes viennent de T4 (couloir Hôpital, toutes les fenêtres) ; le nombre d'établissements, la recherche et la phrase de lecture viennent de E1 (dernière fenêtre, `meta.etablissements`). Les clés `REGROUPE-<dept>` comptent dans les boîtes, pas dans les établissements. Pas de classement national des établissements.
- Filtre « Boîtes » : personnelles (par défaut), organisationnelles, applicatives ; conservé dans l'adresse (`?type=ORG`, `?type=APP`). Hors BAL personnelles, la lecture se fait à la boîte (T4) ; les blocs propres aux praticiens (profession, mode, couverture, annuaire T3) sont masqués, les sélecteurs profession et mode grisés. Pour les applicatives, la carte montre par défaut le nombre de BAL qui envoient.
- Accueil : « Boîtes inactives qui reçoivent encore des messages » (T4 tous types, T3) et « D'où viennent les messages » (messages émis par type de BAL, par fenêtre). Page Méthode : volume mensuel national de messages émis (Q1).

Un bandeau « bêta » rappelle en haut de page que le tableau de bord est en construction. Les lectures proposées ne
félicitent jamais un territoire : au-dessus de la médiane, la formule est « consolider et poursuivre l'effort », la
médiane étant un repère entre territoires et non un objectif atteint. Chaque écran se
termine par un index « Aller à un territoire », régions en titres cliquables et départements en pastilles, pour que la
lecture régionale reste accessible depuis n'importe quelle page.

## Vérifications rapides après redéploiement

* `#/dept/74`, médecins tous modes, sept.-oct. 2026 : couverture en titulaires 68,3 % (1 863 sur 2 729) et en émetteurs 25,8 % (703).
* `#/region/BRE` : le top 10 « annuaire » s'ouvre sur le CH Yves Le Foll (953 BAL inactives sollicitées).
* `#/methode` : les ruptures Mailiz (mars 2026) et sante-ra (mai 2026) sont listées et annotées.
* `#/region/ARA` : l'usage des équipés de la région est la somme des effectifs de ses départements, jamais une moyenne de taux.
* `#/` : 36 084 BAL personnelles non rattachées (4,4 %) en sept.-oct. 2026 ; bandes hachurées sur les fenêtres de mars à juin et juillet-août.

## Règles de lecture intégrées

* Indicateur de référence : la couverture en émetteurs (émetteurs rapportés aux praticiens du territoire, numérateur T1I
  et dénominateur T2, tous deux par département d'inscription), calculée pour les médecins, chirurgiens-dentistes et
  masseurs-kinésithérapeutes seulement. Le bouton « Équipés actifs » bascule sur l'usage des équipés (émetteurs rapportés aux
  détenteurs d'une boîte). Quand la couverture n'est pas disponible (profession sans
  dénominateur territorialisé), la page bascule d'elle-même sur l'usage des équipés et le dit.

* Signal d'activité : « Émetteurs » (par défaut) compte comme actif celui qui a émis au moins un message ; « Connexion »
  compte comme active la boîte qui a émis ou qui s'est connectée depuis le début de la fenêtre, relèves
  automatiques comprises (`bal_actives_plafond`). La connexion n'étant connue qu'à la boîte, ce signal met en avant la part
  des boîtes personnelles actives (chiffre principal, carte, histogramme des régions, tuile principale des fiches) et
  désactive le choix couverture ou équipés actifs. Il reste disponible par mode d'exercice et pour toutes les professions.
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
  signal), sur le seul parc territorialisé et toutes professions confondues. La couverture n'est pas
  calculable sur cette maille, faute de dénombrement des praticiens par couloir. Les sélecteurs de profession et de mode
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
* Couverture : pour les professions autres que médecins, chirurgiens-dentistes et masseurs-kinésithérapeutes, le
  département d'inscription n'est pas renseigné ; la page affiche « dénominateur non disponible pour cette profession ».
