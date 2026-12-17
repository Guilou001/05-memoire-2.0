# Prévision des rendements mensuels et sélection des actions au Canada et aux États-Unis

Guillaume Vaudescal, 16 décembre 2026. [Synthèse illustrée](../README.md) · [Mémoire de 2024](https://github.com/Guilou001/04-memoire-uqam-2024) · [Version précédant les corrections](https://github.com/Guilou001/05-memoire-2.0/tree/819abcfd9a967a1844e90ed54e06d52aff3db910)

## 1. Ce que nous cherchons à mesurer

Lorsque l’on dispose de l’historique des cours, dans quelle mesure l’ajout d’indicateurs économiques permet-il de réduire les erreurs de prévision ? Dans un deuxième temps, cette réduction se traduit-elle par un meilleur classement des titres et par des rendements plus élevés après les coûts de transaction ?

Nous comparons les mêmes familles de modèles sur les mêmes couples titre et mois. Pour chaque pays et chaque famille, nous avons estimé une version à partir des prix seuls, puis une autre en y ajoutant les variables économiques. Chaque variante possède ses propres paramètres sélectionnés avant 2008. L’écart mesure donc la contribution de l’ensemble des changements associés à l’ajout de ces données, y compris le nouveau réglage du modèle.

Les [résultats du mémoire](https://github.com/Guilou001/04-memoire-uqam-2024/blob/main/docs/AUDIT_2026-12-16.md) concernent quatre régressions et quatre classifications. La présente étude compare sept régressions et une combinaison de leurs classements. Nous avons modifié le calendrier, la sélection des titres, les variables, les modèles et les frais. Une différence de rendement entre les deux études ne peut donc être attribuée à une seule correction.

## 2. Données retenues et calendrier

Les séries quotidiennes de prix ajustés proviennent de Yahoo Finance. Les [listes de titres](../scripts/fetch_data.py) comportent 50 titres canadiens et 50 américains. Les titres appartiennent à un ensemble fixé rétrospectivement. Les listes ne reproduisent pas les entrées et sorties historiques des indices.

Nous utilisons le calendrier de l’indice composé S&P/TSX au Canada et du S&P 500 aux États-Unis. Le nom du fichier canadien contient « TSX60 », mais le symbole téléchargé est celui de l’indice composé. Les cours isolés inscrits hors séance ne déterminent pas le prix d’exécution. Si le premier cours du mois manque après le début de cotation d’un titre, la construction du panel s’interrompt.

| Étape | Première date mensuelle | Dernière date mensuelle | Mois |
|---|---|---|---:|
| Estimation initiale après constitution des historiques | Février 2001 | Novembre 2003 | 34 |
| Choix des paramètres | Janvier 2004 | Novembre 2007 | 47 |
| Évaluation chronologique | Janvier 2008 | Avril 2024 | 196 |

Les observations du mois de décembre précédant chacune des deux premières décisions de janvier ne sont pas encore utilisables à ces dates. En effet, la position de décembre prend fin à la première clôture de janvier. Elle ne peut servir à estimer les ordres qui s’exécuteront à cette même clôture.

À compter de 2008, nous réestimons les modèles en janvier avec tous les mois dont le rendement est déjà observé. Les coefficients restent fixes pendant l’année. Les variables utilisées pour classer les titres et les portefeuilles sont mises à jour chaque mois. Les [dates canadiennes](../results/tables/calendrier_canada.csv) et [américaines](../results/tables/calendrier_usa.csv) distinguent le mois civil, la date de transaction et la date de sortie.

Le prix d’exécution est la première clôture du mois. Pour une action i et un mois t, le rendement réalisé est le rapport entre cette clôture au mois t+1 et celle au mois t, diminué de un. La première position est prise le 2 janvier 2008. La dernière prend fin le 1er mai 2024. Les 19 600 rendements ont été comparés aux premières cotations des deux fichiers de prix.

## 3. Variables financières et macroéconomiques

Les [caractéristiques des actions](../src/memoire2/panel.py) utilisent exclusivement les cours antérieurs au premier jour du mois. Nous retenons les rendements sur un, trois et six mois, le rendement des onze mois précédant le dernier mois, et la volatilité des douze derniers rendements mensuels. Nous ajoutons l’écart type des rendements quotidiens et le rendement quotidien maximal du mois écoulé. Chaque mois, nous remplaçons les valeurs par leurs rangs parmi les titres admissibles, ramenés entre −0,5 et 0,5.

Pour le Canada, nous utilisons les 410 séries transformées de [Fortin-Gagnon, Leroux, Stevanovic et Surprenant (2022)](https://www.stevanovic.uqam.ca/DS_LCMD.html). Le fichier local couvre janvier 1981 à avril 2024. Pour les États-Unis, les 126 séries du fichier local correspondent aux 785 mois du millésime de juin 2024 de [FRED-MD, McCracken et Ng](https://www.stlouisfed.org/research/economists/mccracken/fred-databases). La ligne des codes de transformation manquait dans l’extrait utilisé précédemment.

Nous avons vérifié les valeurs et les absences par rapport au fichier officiel. Les [transformations](../src/memoire2/data.py) utilisent les codes associés au nom de chaque série. La [notice de la Réserve fédérale de Saint-Louis](https://files.stlouisfed.org/files/htdocs/econ/mccracken/fred-databases/Appendix_Tables_Update.pdf) détaille les transformations.

| Transformation des données américaines | Nombre de séries |
|---|---:|
| Niveau | 11 |
| Première différence | 19 |
| Logarithme | 10 |
| Première différence du logarithme | 52 |
| Deuxième différence du logarithme | 33 |
| Variation du taux de croissance | 1 |

Un mois manquant dans les niveaux américains reprend la dernière valeur connue avant transformation. En avril 2020, les séries CP3Mx et COMPAPFFx reprennent respectivement 1,35 et 0,70. Le taux du papier commercial à trois mois affiche ainsi une variation nulle. L’écart de taux reste à 0,70. Cette hypothèse rétablit juin 2020 sans employer d’observation de mai.

Nous décalons les observations économiques de deux mois. La liste des variables retenues est fixée à la première date de formation. Pour les lacunes résiduelles des séries transformées, on conserve la dernière observation pendant un mois, puis on utilise la moyenne des observations antérieures disponibles. Cinq séries canadiennes interrompues après septembre 2020 sont concernées. Les [tests de calendrier](../tests/test_dates.py) contrôlent notamment l’absence de remplissage par des valeurs ultérieures.

Les deux bases contiennent des révisions. Une date décalée de deux mois ne garantit pas que toutes les valeurs étaient déjà publiées sous cette forme. Il faudrait connaître les dates de diffusion et les versions successives de chaque série pour mener une étude en temps réel.

## 4. Estimation et validation

Nous avons résumé les séries économiques à l’aide d’une analyse en composantes principales. Nous standardisons chaque série en utilisant sa moyenne et son écart type sur la période d’entraînement. Une seule ligne par mois entre dans cette estimation afin de ne pas augmenter le poids des mois qui comptent davantage de titres.

Les sept caractéristiques financières sont associées aux huit premières composantes et à 21 interactions entre ces caractéristiques et les trois premières composantes. On obtient donc 36 variables, comparativement à sept dans la variante fondée sur les cours seuls. La standardisation et les composantes sont réestimées à chaque nouvelle estimation. La [définition des sept modèles](../src/memoire2/models.py) donne les paramètres fixes et les grilles.

| Méthode | Paramètres comparés | Combinaisons |
|---|---|---:|
| Ridge | Pénalité de 1, 10 ou 100 | 3 |
| Elastic Net | Pénalité de 0,0005, 0,001 ou 0,01 | 3 |
| Forêt aléatoire | 20, 50 ou 100 observations minimales par feuille | 3 |
| Extra Trees | 20, 50 ou 100 observations minimales par feuille | 3 |
| Gradient boosting | Taux de 0,03 ou 0,05 et profondeur de 2 ou 3 | 4 |
| Réseau de neurones | Pénalité de 0,0001, 0,001 ou 0,01 | 3 |
| Ridge non linéaire | 1 000 ou 3 000 transformations de Fourier et pénalité de 100, 1 000 ou 10 000 | 6 |

Pour chaque variante et chaque pays, les 25 combinaisons sont comparées sur les 47 mois de validation. Pour chaque méthode, nous retenons le réglage qui minimise la somme des erreurs au carré. Les deux méthodes qui permettent un arrêt anticipé sur un sous-échantillon aléatoire n’utilisent pas cette option. La graine des modèles est fixée à 123.

Les paramètres retenus et leurs résultats de validation sont disponibles pour le Canada [avec les indicateurs](../results/tables/validation_canada.csv) et [avec les prix seuls](../results/tables/validation_prix_canada.csv), puis pour les États-Unis [avec les indicateurs](../results/tables/validation_usa.csv) et [avec les prix seuls](../results/tables/validation_prix_usa.csv).

À chaque date, nous retranchons la moyenne des prévisions de chaque modèle et divisons les écarts par leur écart type transversal. Un écart type inférieur ou égal à 10⁻¹² donne une contribution nulle. La moyenne des sept scores standardisés fournit le huitième classement. Cette combinaison ne prévoit pas un niveau de rendement.

## 5. Erreur de prévision et classement

Selon la convention de [Gu, Kelly et Xiu (2020)](https://academic.oup.com/rfs/article/33/5/2223/5758276), le R² hors échantillon se calcule comme un moins le rapport entre la somme des erreurs au carré et celle des rendements au carré. La prévision de référence vaut zéro. Nous utilisons des rendements totaux et un taux sans risque nul, ce qui diffère des rendements excédentaires de l’article.

Le contrôle des [prévisions communes](../scripts/placebo.py) attribue à chaque titre la moyenne des prévisions du mois. La prévision commune ne contient aucun rendement réalisé du mois. Elle permet d’évaluer la précision que l’on conserve en supprimant tout classement individuel. Le [tableau](../results/tables/placebo.csv) comprend aussi un R² des écarts à la moyenne mensuelle. Pour ce dernier, nous retranchons les moyennes respectives des rendements observés et prévus uniquement lors de l’évaluation.

Pour mesurer l’apport des données économiques, nous calculons également chaque mois la différence entre les erreurs au carré de la variante financière et celles de la variante enrichie. Nous en prenons la moyenne entre titres, puis entre mois. Une valeur positive favorise la variante enrichie.

Pour le modèle Extra Trees canadien, la statistique associée à cette réduction d’erreur vaut 2,60. Celle de l’écart de rendement net vaut 0,77. La première concerne les erreurs de prévision et la seconde la rémunération du classement. Les erreurs types de [Newey et West](https://www.nber.org/papers/t0055) utilisent six retards mensuels et tiennent compte de la dépendance temporelle. Ces statistiques restent exploratoires, compte tenu du nombre de modèles comparés.

## 6. Pondération et frais de transaction

Chaque côté du portefeuille représente initialement 100 % du capital. Les titres classés parmi les dix premiers reçoivent un poids positif et les dix derniers un poids négatif. S’il reste deux places pour quatre actions à égalité, chacune reçoit 5 % du capital. Les ordres opposés sur un même titre se compensent. Une prévision identique pour tous les titres laisse le portefeuille sans position.

Nous calculons les poids avant transaction en multipliant chaque poids précédent par un plus le rendement du titre, puis en divisant par un plus le rendement net du portefeuille. Le montant échangé est la somme des variations absolues entre ces poids et les nouveaux poids visés. Les coûts de transaction correspondent à 0,001 fois ce montant. La trésorerie finance les frais et ne rapporte aucun intérêt.

La constitution initiale représente deux fois le capital pour une stratégie à dix achats et dix ventes et une fois le capital pour la référence équipondérée. Les deux références suivent la même règle de frais. La valeur finale est mesurée avant liquidation. Les coûts d’emprunt, les contraintes de disponibilité des titres et les écarts variables entre cours acheteur et vendeur restent exclus.

La règle mécanique classe les titres selon leur momentum divisé par leur volatilité mensuelle sur douze mois. Les scores publiés pour le [Canada](../results/tables/momentum_canada.csv) et les [États-Unis](../results/tables/momentum_usa.csv) sont calculés avant la transformation en rangs. Ce choix s’inscrit dans la discussion sur les modèles complexes et le momentum de [Nagel (2025)](https://www.nber.org/papers/w34104). Il s’agit d’une référence propre à cette étude.

## 7. Résultats après frais

Le taux de croissance annuel composé est obtenu en multipliant les facteurs de rendement mensuels, puis en élevant le produit à la puissance 12/196 et en retranchant un. Les [séries canadiennes](../results/tables/mensuel_canada.csv) et [américaines](../results/tables/mensuel_usa.csv) fournissent les rendements bruts et nets, les montants échangés et les nombres de positions. Les deux colonnes par pays comparent les variantes avec les mêmes dates et la même hypothèse de coûts.

| Modèle | Canada, cours seuls | Canada, avec indicateurs | États-Unis, cours seuls | États-Unis, avec indicateurs |
|---|---:|---:|---:|---:|
| Ridge | −6,94 % | −3,60 % | −0,76 % | −3,40 % |
| Elastic Net | −8,12 % | −2,82 % | 0,00 % | 0,00 % |
| Forêt aléatoire | −6,39 % | 0,92 % | −2,81 % | −6,21 % |
| Extra Trees | −4,39 % | −1,36 % | 0,34 % | −1,74 % |
| Gradient boosting | −6,89 % | 0,69 % | −2,33 % | −4,20 % |
| Réseau de neurones | −1,79 % | −1,99 % | −4,87 % | −5,76 % |
| Ridge non linéaire | −4,74 % | −4,14 % | −2,84 % | −4,85 % |
| Combinaison | −2,25 % | −0,64 % | −3,34 % | −3,91 % |

En comparant les rendements annuels composés, l’ajout des indicateurs améliore sept des huit stratégies au Canada, combinaison comprise. Aux États-Unis, sept obtiennent un résultat inférieur et Elastic Net demeure sans position dans les deux variantes. Les différences de rendement annuel composé et les moyennes d’écarts mensuels ne coïncident pas nécessairement, puisque la composition dépend également de la volatilité.

## 8. Stabilité du classement et essais multiples

Nous calculons le ratio de Sharpe en divisant le rendement mensuel net moyen par son écart type et en multipliant le quotient par la racine de douze. La baisse maximale est mesurée à partir du plus haut niveau déjà atteint, mise initiale incluse.

Pour le [ratio de Sharpe déflaté](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf), nous mesurons la dispersion des ratios mensuels sur les 196 mêmes mois. Les sept stratégies comparables incluent la combinaison et excluent Elastic Net, dont le ratio est indéfini sur au moins une partie des observations. Nous n’avons pas mélangé les 25 essais de validation de 47 mois et les résultats des modèles sur 196 mois.

Au Canada, le meilleur ratio annualisé atteint 0,148, comparativement à un seuil estimé de 0,218. Aux États-Unis, les sept ratios sont négatifs et le seuil vaut 0,225. Les valeurs déflatées maximales sont de 0,390 et de 0,111. Le calcul utilise sept essais comme hypothèse de travail. Les rendements sont corrélés et ce calcul ne couvre pas l’ensemble des variantes envisagées depuis 2024.

La [validation symétrique de Bailey et ses coauteurs (2017)](https://scholarworks.wmich.edu/math_pubs/42/) porte directement sur les rendements mensuels nets issus de l’évaluation chronologique. Nous constituons huit blocs de 24 ou 25 mois, puis examinons les 70 choix possibles de quatre blocs. Le ratio est recalculé sur les mois réunis de chaque moitié. Nous retenons la stratégie ayant le meilleur ratio sur une moitié et examinons son rang sur l’autre. Les gagnants ex æquo se partagent le poids de la partition.

Le rang est strictement inférieur à la médiane dans 59 partitions au Canada et 38 aux États-Unis. Avec sept rangs équiprobables sans égalité, trois sont strictement sous la médiane (3/7). Ces fréquences décrivent la sensibilité du classement et ne donnent pas une probabilité de perte future.

Le contrôle combinatoire complémentaire utilise les 28 paires de blocs possibles. Pour chaque paire, nous excluons les mois retenus et les treize mois de part et d’autre de l’estimation. Chaque intervalle de test non contigu commence en liquidités. Les [grilles canadienne](../results/tables/cpcv_sharpe_canada.csv) et [américaine](../results/tables/cpcv_sharpe_usa.csv) indiquent les moyennes des ratios définis par bloc. Les estimations peuvent utiliser des mois postérieurs aux blocs évalués. Ces résultats descriptifs n’entrent ni dans les prévisions chronologiques ni dans le calcul des 70 partitions.

## 9. Portée de l’étude principale et reproduction

Les résultats sont calculés sur les fichiers conservés pour cette étude. Le délai de publication de deux mois, le taux de trésorerie nul et les coûts de 0,10 % sont des hypothèses. Les [expériences complémentaires](EXPERIENCES.md) reprennent séparément le choix des données économiques, les révisions et la composition des portefeuilles. Les résultats des 50 actions par pays restent conditionnels aux titres retenus. Le [protocole prospectif](PROTOCOLE_HORS_PERIODE.md) porte sur une autre période et sur des secteurs américains.

Les fichiers publiés permettent de vérifier les résultats sans accès aux données brutes. Avec Python 3.12 et uv, ces commandes s’exécutent depuis la racine du dépôt.

```bash
uv sync --locked --all-extras
uv run ruff check src tests scripts
uv run pytest
uv run python scripts/placebo.py
uv run m2 figures --country both
```

Les [tests hors ligne](../tests/test_published.py) reconstruisent 36 séries de 196 rendements, y compris les deux références de chaque pays. Les [tests du protocole](../tests/test_protocol.py) vérifient également les périodes d’apprentissage, les résultats du contrôle par prévision commune et les 70 partitions.

Pour réestimer les modèles, il faut d’abord disposer des cours ajustés et des fichiers économiques. Les fichiers bruts de Yahoo Finance restent à usage personnel et ne sont pas redistribués.

1. Télécharger les cours et les dates de séance avec `uv run python scripts/fetch_data.py`. Les fichiers déjà présents sont conservés.
2. Déposer le fichier canadien mensuel équilibré et transformé `balanced_can_md.csv` sous `data/raw/macro_data.csv`. L’extrait de l’étude se termine en avril 2024. Le [site de la LCDMA](https://www.stevanovic.uqam.ca/DS_LCMD.html) diffuse des mises à jour. Des observations révisées peuvent entraîner des différences.
3. Extraire `FRED-MD_2024m06.csv` de l’[archive de la Fed de Saint-Louis](https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/historical-vintages-of-fred-md-2015-01-to-2025-12.zip) et le déposer sous `data/raw/Fred-MD.csv`. Le lecteur accepte le fichier natif avec ses codes et l’extrait historique séparé par des points-virgules.
4. Comparer au besoin les [empreintes des six fichiers](empreintes.sha256) avec `shasum -a 256 -c docs/empreintes.sha256`. Le fichier FRED-MD natif et l’extrait historique ont des présentations différentes. Nous avons vérifié l’égalité de leurs 126 séries après transformation.
5. Lancer `make run` pour réestimer les deux variantes de chaque modèle, mettre à jour les résultats et redessiner les figures. La commande courte `uv run m2 run --country canada --fast` écrit ses résultats dans `results/essai/` et conserve les tableaux principaux.
6. Pour compiler le [rapport](../rapport/rapport.pdf) à partir de sa [source](../rapport/rapport.typ), exécuter `typst compile --root . rapport/rapport.typ`.

Une deuxième exécution dans un dossier distinct a retrouvé les 24 fichiers de prévisions et de résultats des deux pays, avant création des figures et du contrôle commun. Les nouveaux téléchargements des cours ajustés et les données économiques révisées peuvent différer des fichiers de l’étude.
