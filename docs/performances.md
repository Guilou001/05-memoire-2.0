# Temps de calcul et concordance des résultats

Pour les prévisions canadiennes de 2015, l’estimation des sept modèles et le calcul de leurs prévisions prennent **1,09 seconde** en médiane, comparativement à **4,00 secondes** avec le programme précédent. Les deux versions classent les 50 titres dans le même ordre pour chacun des douze mois.

![Durées médianes des sept modèles, de la forêt aléatoire seule et du calcul de 32 portefeuilles.](../results/figures/bench_calcul.png)

## Que mesure cette comparaison ?

Nous avons retenu l’année 2015, située vers le milieu de la période d’évaluation. Les modèles utilisent les cours des titres et les indicateurs de l’économie canadienne. Chaque estimation porte sur 8 300 observations mensuelles, de février 2001 à novembre 2014. Elle donne lieu à 600 prévisions, soit 50 titres pendant douze mois.

Les [paramètres choisis avant 2008](../results/tables/validation_canada.csv) restent les mêmes. Une première exécution de chaque version permet de charger les bibliothèques. Nous effectuons ensuite six mesures par version en inversant l’ordre de passage à chaque répétition. Le rapport des temps correspond à la médiane des durées initiales divisée par la médiane des nouvelles durées.

| Calcul | Durée médiane initiale | Nouvelle durée médiane | Rapport des durées |
|---|---:|---:|---:|
| Estimation et prévision des sept modèles | 3,997 s | 1,089 s | 3,67 |
| Forêt aléatoire seule, 300 arbres | 2,793 s | 0,509 s | 5,48 |
| Constitution et rééquilibrage de 32 portefeuilles | 0,202 s | 0,031 s | 6,54 |

La première ligne comprend déjà la forêt aléatoire. La dernière mesure un exercice distinct. Pour chaque pays, on dispose des prévisions de sept modèles et de leur combinaison, avec et sans indicateurs économiques. Nous calculons donc le rendement de 32 portefeuilles sur 196 mois chacun, de janvier 2008 à avril 2024.

Les [mesures individuelles](../results/tables/bench_calcul.csv) donnent de 3,75 à 4,26 secondes pour les sept modèles avant optimisation et de 1,03 à 1,24 seconde après optimisation. Il s’agit de durées observées sur un ordinateur sous macOS, d’architecture ARM64, avec Python 3.12.14 et scikit-learn 1.9.0. Le temps dépend notamment du nombre de processeurs disponibles et de leur utilisation par les autres programmes.

Les mesures excluent la lecture des fichiers, la constitution du panel initial, le choix des paramètres, la validation par blocs et la production des figures. Le gain de 72,8 % porte sur l’estimation et la prévision d’une année au Canada. Le gain sur la durée de l’étude complète reste à mesurer.

## D’où provient la réduction du temps de calcul ?

**La forêt aléatoire et Extra Trees.** Chaque arbre peut être estimé indépendamment des autres. Nous avons réparti cette tâche entre quinze fils d’exécution, comparativement à deux dans le programme initial. Nous additionnons ensuite les prévisions dans l’ordre des arbres afin de rendre les arrondis reproductibles. Le calcul de la forêt seule renseigne sur le gain associé à ce changement. La comparaison n’est donc pas faite à nombre de fils identique.

[Wright et Ziegler (2017)](https://www.jstatsoft.org/article/view/v077i01) ont étudié le temps et la mémoire nécessaires à l’estimation de forêts de grande dimension avec leur programme C++ *ranger*. Dans notre application, [scikit-learn estime déjà les arbres en code compilé](https://github.com/scikit-learn/scikit-learn/blob/1.9.0/sklearn/ensemble/_forest.py). En conservant cet estimateur, nous pouvons contrôler les mêmes tirages et les mêmes règles de partition. Nous n’avons pas comparé directement les performances de C++, de Rust et de Python.

**Les variables macroéconomiques.** Auparavant, chaque modèle réestimait la même analyse en composantes principales sur les mêmes dates. Le [programme](../src/memoire2/runner.py) calcule maintenant les composantes et leurs interactions une seule fois par échantillon et par configuration. Dès que les dates changent, il recommence l’estimation à partir des seules observations d’apprentissage de la nouvelle période.

**La sélection des titres.** Le [calcul des positions](../src/memoire2/portfolio.py) classe simultanément plusieurs mois en conservant un classement distinct par mois. À chaque date, les titres ex æquo se partagent les places disponibles. Le calcul des coûts demeure chronologique, puisque les positions avant transaction dépendent du rendement net du mois précédent.

## Comment avons-nous vérifié les résultats ?

Pour les prévisions canadiennes de 2015, le plus grand écart absolu entre les deux versions est de 1,39 × 10⁻¹⁷ en rendement décimal, toutes répétitions confondues. Nous avons également comparé les rangs aux prévisions archivées avant l’optimisation. Aucun rang n’a changé.

Nous avons aussi [réestimé la forêt aléatoire et Extra Trees](../results/tables/bench_parite.csv) au Canada et aux États-Unis, avec et sans les indicateurs économiques. Pour ce contrôle, les fichiers de cours sont arrêtés en avril 2024. La dernière position évaluable est donc celle de mars 2024. Les huit séries couvrent chacune 195 mois à partir de janvier 2008. Sur 78 000 prévisions, l’écart maximal avec les archives atteint 2,78 × 10⁻¹⁷. Aucun rang ni aucun rendement net ne change.

Sur les 6 272 observations mensuelles de portefeuille, les rendements bruts et nets, les montants négociés et les nombres de positions achetées et vendues coïncident exactement avec le calcul par ligne. Un [deuxième contrôle](../tests/test_published.py) part de 100 $ en espèces et suit séparément les montants détenus et la trésorerie. Les [tests de parité](../tests/test_bench_parite.py) couvrent les ex æquo, les données manquantes et le changement de période d’apprentissage.

## Reproduction

Le [script de chronométrage](../scripts/bench_memoire.py) reprend les opérations de la [version initiale](https://github.com/Guilou001/05-memoire-2.0/tree/3840b752a310e88c4d7a8091e05ab198c6d88794). Le calcul des portefeuilles utilise les prévisions publiques. La figure peut être régénérée directement à partir du tableau des durées publiées.

```bash
uv run pytest tests/test_bench_parite.py tests/test_published.py tests/test_portfolio_costs.py
uv run python scripts/bench_memoire.py
uv run python scripts/bench_figure.py
```

Pour inclure les estimations, il faut aussi disposer des [cours et des séries économiques du Canada](ETUDE_DETAILLEE.md). La commande suivante dépose les mesures locales dans un fichier distinct. Elle limite les calculs matriciels à un fil pour éviter de multiplier les [tâches exécutées en parallèle](https://scikit-learn.org/stable/computing/parallelism.html).

```bash
mkdir -p logs
VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run python scripts/bench_memoire.py --modeles --repetitions 6 --sortie logs/bench_local.csv
```

Le contrôle des deux forêts utilise les données brutes des deux pays et reproduit les résultats des huit séries de prévisions.

```bash
VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run python scripts/bench_memoire.py --verifier-forets --sortie logs/parite_locale.csv
```

Par défaut, l’entraînement des arbres utilise tous les processeurs que le système met à la disposition de Joblib. La variable `M2_TREE_JOBS` permet d’en limiter le nombre. Par exemple, `M2_TREE_JOBS=2` permet de comparer les deux versions avec deux fils pour l’estimation des arbres.

## Qu’apporte le calcul en C++ pour les frais de transaction ?

Pour les [32 portefeuilles et 41 tarifs](../results/tables/frais.csv), le calcul porte sur 257 152 rendements mensuels nets. Les tarifs partagent les poids cibles et les rendements bruts. Le capital de chaque scénario évolue séparément. Le [noyau C++17](../native/frais.cpp) traite les tarifs consécutifs en mémoire et conserve le calcul chronologique d’un mois à l’autre.

Sur [dix mesures alternées](../results/tables/bench_frais.csv) après échauffement, la médiane passe de 38,13 ms avec NumPy à 2,69 ms avec C++ sur la machine de l’étude, soit un rapport de 14,19. Nous mesurons le calcul des rendements nets une fois les poids formés, en incluant les vérifications et l’appel depuis Python. La lecture, le classement, la compilation et l’écriture des tableaux sont exclus. Pour une exécution isolée, la compilation peut coûter davantage que le temps gagné.

Le plus grand écart absolu de rendement mensuel entre les deux calculs est inférieur à 10⁻¹⁶. Le compilateur utilisé est Apple Clang 21.0.0 sur ARM64, avec optimisation `-O3` et contraction des opérations flottantes désactivée. Le [test comptable](../tests/test_experiences.py) reconstitue les ordres en dollars. Les résultats au tarif de 0,10 % sont également confrontés aux 32 rendements annuels de l’étude.

```bash
uv run python scripts/frais.py
uv run python scripts/frais.py --cpp
uv run python scripts/frais.py --benchmark
```

La première commande utilise NumPy. Les deux suivantes nécessitent un compilateur C++17 sur macOS ou Linux. La dernière enregistre les chronométrages locaux dans `results/essai/`. Le moteur natif reste facultatif et les deux méthodes produisent la même analyse.

## Réestimation de l’étude complète

Dans un dossier distinct, nous avons relancé la validation, l’estimation des sept modèles avec et sans indicateurs, la construction des portefeuilles et les 28 paires de blocs de chaque pays. Avec huit fils pour les arbres, l’exécution a pris environ 74 secondes au Canada et 87 aux États-Unis, hors figures. Cette mesure unique décrit une exécution. Nous n’en déduisons aucun facteur d’accélération sur l’étude entière.

Sur les quatre fichiers de prévisions, l’écart maximal atteint 1,89 × 10⁻¹⁵. Tous les rangs demeurent identiques. Les 7 056 rendements mensuels nets coïncident avec les tableaux archivés, y compris les références. Les mesures de performance, les partitions, la validation et les ratios de Sharpe par bloc sont retrouvés à 10⁻¹¹ près.
