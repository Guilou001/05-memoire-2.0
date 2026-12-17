# Les dates de diffusion et le choix des titres dans la prévision des rendements

[Étude principale](../README.md) · [États-Unis](vintages_us.md) · [Composition des fonds et des secteurs](survie.md) · [Protocole prospectif](PROTOCOLE_HORS_PERIODE.md) · [Calcul et chronométrage](performances.md)

## Que peut-on attribuer à la révision des données ?

La valeur que l’on attribue à la production du mois de janvier dépend de l’information dont dispose Statistique Canada au moment où l’organisme publie cette estimation. Lors des diffusions suivantes, elle peut changer. Pour établir ce que le gestionnaire aurait pu observer, il faut donc connaître à la fois le mois auquel se rapporte le PIB et la date à laquelle l’estimation a été diffusée.

[Croushore et Stark](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists) proposent de conserver ces éditions successives. Un **millésime** réunit les valeurs des séries dans une édition datée de la base. Pour les obligations américaines, [Ghysels, Horan et Moench](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr581.pdf) étudient les conséquences des révisions sur les conclusions relatives à la prévisibilité des rendements. Nous appliquons ce principe aux actions en conservant les mêmes observations boursières dans les quatre estimations d’Extra Trees.

### Canada

Nous utilisons les tableaux historiques de Statistique Canada sur le [PIB mensuel par industrie](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=3610049101) et [l’inflation fondamentale](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=1810025901). Ces tableaux indiquent la date de diffusion dans *Le Quotidien*. Il s’agit de la date de publication de l’estimation, distincte de la date de téléchargement du fichier.

- Pour l’ensemble de l’économie, les industries productrices de biens et celles des services, nous calculons 100 fois la variation mensuelle du logarithme du PIB réel désaisonnalisé. Les deux niveaux proviennent toujours de la même publication.
- Pour l’IPC-commun, l’IPC-médian et l’IPC-tronqué, nous retenons les taux de variation sur douze mois tels qu’ils sont publiés. Ces trois mesures cherchent à dégager la tendance sous-jacente de l’inflation.
- Pour constituer le portefeuille du mois t, la diffusion doit précéder le premier jour civil de t. Nous retenons le dernier mois commun aux trois séries d’une même source, au plus tard en t−2. Chaque ligne historique reste figée, y compris lors des estimations suivantes.

En avril 2024, les chiffres du PIB les plus récents portaient sur janvier et avaient été diffusés le 28 mars. Les chiffres de l’inflation de février étaient disponibles depuis le 19 mars. Cette différence de calendrier est fréquente. Sur les 52 mois d’évaluation, le dernier mois du PIB remonte à t−3 dans 45 cas et à t−4 dans sept cas. L’inflation est disponible en t−2 pendant les 52 mois. On peut le vérifier dans le [calendrier des 88 décisions](../results/tables/vintages_ca_calendrier.csv).

Les trois estimations avec indicateurs utilisent les six mêmes séries. La première s’appuie sur les publications historiques. Dans la deuxième, nous conservons les mêmes mois de référence et prenons les valeurs publiées le 25 juin 2024 pour les prix et le 28 juin pour le PIB. Dans la troisième, nous utilisons les éditions de juin et ramenons toutes les références à t−2. Les deux dernières simulations sont rétrospectives. La comparaison des deux premières renseigne sur les révisions. Celle des deux dernières renseigne sur le calendrier.

La première publication du tableau sur l’inflation fondamentale date de décembre 2016. L’apprentissage débute donc avec les décisions de janvier 2017. La première estimation se termine en novembre 2019, avant la décision de janvier 2020. Nous réestimons chaque année avec les rendements déjà réalisés. La dernière position mensuelle débute en avril 2024. Les positions rapportent le rendement entre les premières clôtures de deux mois consécutifs.

Nous conservons 300 arbres, 50 observations au moins par feuille et une fraction de variables de 0,3. Chaque version utilise les sept caractéristiques boursières de l’étude. L’analyse en composantes principales conserve les six composantes canadiennes et les interactions des trois premières avec les caractéristiques des titres. Ce choix permet aux modèles de tenir compte des mêmes variables que la version boursière. Il diffère de la comparaison principale à 410 indicateurs et à paramètres sélectionnés par validation.

### Les résultats sont-ils sensibles au tirage des arbres ?

Lors des deux premiers tirages, les rendements annuels composés après frais de la stratégie canadienne fondée sur les publications historiques sont de 3,79 % et de 13,99 %. Nous avons poursuivi ce contrôle exploratoire avec les graines consécutives de 123 à 142. Nous publions [les vingt résultats pour chaque variante](../results/tables/vintages_ca.csv), sans retenir la graine la plus favorable.

![Vingt estimations canadiennes pour chaque choix de données.](../results/figures/millesimes_canada.png)

L’ajout des indicateurs disponibles à la date de formation améliore le R² une fois sur vingt et le rendement annuel composé après frais dix-sept fois sur vingt. La corrélation de rang moyenne entre rendements prévus et réalisés augmente dans les vingt cas. La médiane de cette corrélation passe de 0,021 à 0,047. Le classement reste donc peu lié à celui des rendements réalisés.

La médiane des vingt rendements annuels composés décrit la distribution des résultats. Pour mesurer l’incertitude de l’avantage mensuel, nous prenons la différence de rendement net entre les deux versions pour chaque tirage, puis sa moyenne par mois. Nous disposons alors de 52 observations. Le calcul de [Newey et West](https://www.nber.org/papers/t0055) tient compte de six retards mensuels. L’intervalle à 95 % repose sur l’approximation normale, sans ajustement de petite taille.

L’avantage moyen de la version historique par rapport aux cours seuls est de 0,36 point de pourcentage par mois. L’[intervalle estimé](../results/tables/vintages_ca_intervalles.csv) va de −0,86 à +1,58 point. Par rapport aux données révisées aux mêmes dates, l’écart moyen est de −0,21 point, avec un intervalle de −1,19 à +0,78 point. Les mêmes épisodes boursiers se reproduisent dans tous les tirages. L’incertitude sur le rendement demeure donc importante.

### États-Unis

La [comparaison américaine](vintages_us.md) porte sur 18 indicateurs, deux tirages et 196 mois. On ne peut attribuer à une différence entre les pays un écart qui peut aussi tenir aux séries retenues, à la durée de l’étude ou à la transformation des données. Les échantillons de 50 actions par pays restent fixes pour isoler l’effet des millésimes. L’[exercice sectoriel](survie.md) change ensuite d’univers.

### Les deux versions retiennent-elles les mêmes actions ?

Dans chaque pays, nous comparons la version historique et la version révisée sur les mêmes mois d’observation. Nous gardons le même tirage pour les deux estimations. Pour chaque titre acheté de part et d’autre, nous retenons le plus petit des deux poids. Nous divisons leur somme par 10 %, soit le poids d’une position entière. Nous procédons de la même façon pour les ventes à découvert en prenant la valeur absolue des poids. Une place partagée entre deux titres ex æquo compte ainsi pour deux demi-positions. Une inversion désigne un titre acheté dans une version et vendu à découvert dans l’autre.

| Échantillon d’Extra Trees | Achats communs sur dix | Ventes à découvert communes sur dix | Inversions par mois |
|---|---:|---:|---:|
| [Canada, 52 mois et 20 tirages](../results/tables/vintages_ca_positions.csv) | 6,74 | 4,30 | 0,63 |
| [États-Unis, 196 mois et 2 tirages](../results/tables/vintages_us_positions.csv) | 5,46 | 4,81 | 0,70 |

Le tableau présente les moyennes mensuelles sur la période de chaque pays. La figure américaine montre les moyennes mobiles sur douze mois. Les révisions touchent à la fois les données qui servent à estimer les arbres et celles qui servent à prévoir les rendements.

![Achats et ventes à découvert en commun pour les deux versions américaines d’Extra Trees.](../results/figures/positions_revisions.png)

## Combien de comparaisons a-t-on faites ?

Dans l’étude principale, chacun des sept modèles donne lieu à une comparaison de précision dans chaque pays. Comme le soulignent [Harvey, Liu et Zhu](https://www.nber.org/papers/w20592), le nombre de relations examinées intervient dans l’interprétation statistique. Nous regroupons les 14 comparaisons de précision et appliquons la [procédure séquentielle de Holm (1979)](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf). Le classement combiné demeure exclu puisqu’il ne prévoit aucun rendement en unités monétaires ou en pourcentage.

Pour chaque titre et chaque mois, nous soustrayons le carré de l’écart obtenu avec les indicateurs de celui obtenu avec les cours seuls. Nous calculons la moyenne des 50 différences par mois. Le rapport entre la moyenne sur 196 mois et son erreur type de Newey et West à six retards donne la statistique de chaque modèle. Nous utilisons des probabilités bilatérales par approximation normale. Les [valeurs p](../results/tables/comparaisons.csv) augmentent ensuite selon le nombre de comparaisons restant à examiner dans l’ordre de Holm.

Le cas canadien d’Extra Trees donne la plus petite valeur p, soit 0,0094. Sa valeur ajustée est de 0,1320. Aucun des quatorze écarts ne franchit le seuil de 5 % après ajustement. Il s’agit d’une vérification exploratoire. Cette famille ne couvre ni les variantes étudiées après lecture des résultats ni les choix de portefeuille. Elle ne permet pas d’affirmer l’égalité des modèles.

## Les coûts de transaction et la composition du portefeuille

[Jensen, Kelly, Malamud et Pedersen (2026)](https://research.cbs.dk/en/publications/machine-learning-and-the-implementable-efficient-frontier-2/) intègrent les coûts dans le choix des portefeuilles. Nous étudions une question plus restreinte. Pour un classement donné, à quel tarif la fréquence des opérations absorbe-t-elle le rendement brut ?

Les [41 tarifs](../results/tables/frais.csv) vont de 0 à 20 points de base par tranche de 0,5. Pour chacun, la simulation reprend la mise initiale. Chaque mois, le montant à négocier tient compte des poids qui ont varié avec les prix et le capital net des frais précédents. Les coûts ne sont donc pas retranchés une seule fois du rendement final. Nous évaluons les sept modèles et leur combinaison avec les deux ensembles de données pour chaque pays. Aucun tarif n’est optimisé.

## Reproduction et données nécessaires

Les cours des deux pays et leurs indices de référence sont ceux du [protocole initial](ETUDE_DETAILLEE.md). Les fichiers bruts restent locaux. Pour les chiffres des deux tableaux canadiens, le lecteur vérifie les empreintes des six séries transformées pour les trois variantes à dix décimales. Si Statistique Canada modifie une ancienne publication ou si le cache local est altéré, le calcul s’arrête. Les ajouts postérieurs à juin 2024 sont hors du champ de cette comparaison.

```bash
uv run python scripts/comparaisons.py
uv run python scripts/frais.py --cpp
uv run python scripts/vintages_ca.py --download
uv run python scripts/vintages_us.py --download --calendar
uv run python scripts/vintages_us_verify.py
uv run python scripts/survie_fonds.py --download
uv run python scripts/survie.py --download
uv run python scripts/survie.py --delayed
uv run python scripts/survie.py --direct
uv run python scripts/hors_periode.py historique
uv run python scripts/robustesse.py
uv run python scripts/figures_etude.py
```

Le [tableau du PIB](https://www150.statcan.gc.ca/n1/tbl/csv/36100491-eng.zip) représente environ 510 Mo compressés dans l’édition utilisée. Le lecteur extrait les trois agrégats par blocs. Le premier calcul est plus long que les suivants. Les estimations indépendantes utilisent au plus quatre processus par défaut. La variable `M2_VINTAGE_JOBS=1` permet de refaire les calculs en série. Les deux méthodes ont produit les mêmes fichiers mensuels et les mêmes tableaux de synthèse au Canada et aux États-Unis.

Pour l’exercice sectoriel, conserver la [livraison d’octobre 2026 de Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_49_ind_port.html). La bibliothèque met à jour ses téléchargements. Si le fichier courant diffère, le lecteur d’apprentissage refuse de substituer une autre édition au fichier enregistré. Les tableaux, les figures et les tests des statistiques restent utilisables sans ces données.
