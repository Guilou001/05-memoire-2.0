# Que pesaient en 2007 les titres dont le symbole est absent en 2024 ?

Le 31 décembre 2007, le fonds EWC détenait des actions de Nortel Networks et le fonds IVV, des actions de Lehman Brothers. [Lehman Brothers](https://www.sec.gov/Archives/edgar/data/806085/000110465908059632/a08-22764_48k.htm) s’est placée sous la protection du chapitre 11 le 15 septembre 2008. [Nortel](https://www.sec.gov/Archives/edgar/data/72911/000119312512225014/d332622d10q.htm) a entrepris des démarches de protection contre ses créanciers le 14 janvier 2009. Que se passe-t-il si nous choisissons les titres à partir de la composition des fonds en avril 2024 ?

[Daniel, Sornette et Wohrmann (2008)](https://arxiv.org/abs/0810.1922) étudient la façon dont le choix de la composition finale d’un indice peut modifier l’évaluation de la performance passée. [Shumway (1997)](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x) examine une autre difficulté. Même lorsque l’on retrouve l’entreprise dans les données, son dernier rendement peut manquer au moment de sa radiation.

## La composition des deux fonds à la fin de 2007

Nous avons retenu les relevés de deux fonds négociés en Bourse, [iShares MSCI Canada ETF (EWC)](https://www.ishares.com/us/products/239615/ishares-msci-canada-etf-ewc) et [iShares Core S&P 500 ETF (IVV)](https://www.ishares.com/us/products/239726/ishares-core-sp-500-etf). Pour chaque fonds, nous avons comparé les positions en actions de chaque fin d’année, de 2007 à 2023, à celles du 30 avril 2024.

| Fonds | Lignes d’actions en décembre 2007 | Symboles absents en avril 2024 | Part de la valeur des actions de 2007 |
|---|---:|---:|---:|
| EWC, Canada | 108 | 61 | 40,29 % |
| IVV, États-Unis | 500 | 271 | 37,25 % |

Les [36 relevés analysés](../results/tables/survie_fonds.csv) permettent de distinguer le nombre de positions de leur poids. Pour EWC, on ne retrouve plus les symboles de plus de la moitié des positions de 2007. Ces positions représentaient environ 40 % de la valeur marchande des actions du fonds.

Nous comparons les symboles figurant dans les archives d’iShares. Un symbole vide, manquant ou utilisé plusieurs fois dans le même relevé reste indéterminé. Dans IVV, deux lignes de 2007 portent le symbole MRK. Elles entrent dans la valeur totale des actions et sont exclues du montant attribué aux symboles absents.

Une fusion, un changement de symbole ou une sortie de l’indice peuvent également expliquer une absence. De plus, le fournisseur peut actualiser un symbole dans les relevés antérieurs. Cette mesure décrit le renouvellement des positions de deux fonds distincts des échantillons de 50 titres du mémoire. Elle ne permet d’estimer ni la fréquence des faillites ni le rendement qu’aurait obtenu le gestionnaire en détenant les titres jusqu’à leur sortie.

## La sélection de dix secteurs parmi quarante-neuf

Pour élargir la comparaison aux sociétés qui étaient cotées à l’époque, nous avons repris la prévision des rendements sur les [49 portefeuilles sectoriels américains de Kenneth French](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_49_ind_port.html). Chaque année, à la fin de juin, les actions du NYSE, de l’AMEX et du Nasdaq sont réparties selon leur secteur d’activité. La [bibliothèque de données](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/data_library.html) précise que les séries quotidiennes retirent les actions après la date de radiation enregistrée par le CRSP.

Nous avons composé les rendements quotidiens publiés pour chaque secteur, distributions comprises. Pour chaque mois, le rendement à prévoir va de la première clôture à la première clôture du mois suivant. Les 196 dates d’achat et de sortie coïncident avec le [calendrier des 50 actions américaines](../results/tables/calendrier_usa.csv), du 2 janvier 2008 au 1er mai 2024.

Dans le premier exercice, les variables boursières utilisent les rendements jusqu’à la fin du mois précédent. Nous avons réestimé **Extra Trees** chaque année, avec 300 arbres et au moins 50 observations par feuille. Nous conservons les mêmes paramètres pour les trois versions du modèle. Les [18 séries économiques](vintages_us.md) sont issues soit des millésimes historiques de FRED-MD, soit du fichier révisé de juin 2024 aux mêmes dates d’observation.

Chaque mois, nous achetons les dix portefeuilles sectoriels dont le rendement prévu est le plus élevé et vendons à découvert les dix derniers. Pour chaque dollar de capital, un dollar est investi de chaque côté. Le coût de 0,10 % s’applique à chaque montant négocié entre les secteurs. Il exclut les opérations à l’intérieur des secteurs et les frais d’emprunt des actions.

### Lorsque la pondération des sociétés dépend de leur capitalisation

| Données fournies à Extra Trees | R² hors échantillon | Rendement annuel composé brut | Rendement annuel composé net |
|---|---:|---:|---:|
| Rendements boursiers seuls | 0,79 % | −1,14 % | −3,83 % |
| Millésimes historiques | −1,67 % | −0,64 % | −3,91 % |
| Indicateurs révisés aux mêmes dates | −2,71 % | 1,42 % | −1,74 % |

Pour le tirage initial des arbres (graine 123), les indicateurs historiques améliorent le rendement brut du portefeuille. La valeur mensuelle des achats et des ventes passe toutefois de 229,50 $ à 278,21 $ pour 100 $ de capital. Après frais, l’écart de rendement annuel composé s’inverse.

Le [tableau des résultats](../results/tables/survie_secteurs.csv) présente également les statistiques de Newey et West à six retards. Nous calculons d’abord chaque mois la moyenne des écarts au carré sur les 49 secteurs. La statistique associée à la réduction de cette moyenne avec les indicateurs historiques vaut −0,93. Celle de l’écart de rendement mensuel net vaut 0,10. Aucune ne permet de conclure à un gain au seuil bilatéral de 5 %.

### Lorsque chaque société reçoit le même poids dans son secteur

Avec les cours seuls, le rendement annuel composé net passe à 2,84 %. Avec les indicateurs historiques, il s’établit à −0,61 %. En répétant l’estimation avec un autre tirage des arbres (graine 124), nous obtenons respectivement 2,13 % et 0,83 %. Dans les deux cas, le portefeuille constitué à partir des cours seuls obtient le rendement net le plus élevé. Le signe du rendement du portefeuille avec les données économiques dépend du tirage.

### Quand les rendements sectoriels deviennent-ils disponibles ?

La bibliothèque de French est mise à jour après la fin du mois et les historiques peuvent être révisés. Nous avons donc refait l’exercice en limitant les observations boursières à la fin du quatrième mois précédant la décision. Pour la réestimation de janvier, les rendements disponibles s’arrêtent en septembre. La dernière position utilisée pour l’apprentissage est donc celle d’août, dénouée en septembre.

Avec ce [délai de quatre mois](../results/tables/survie_secteurs_delai.csv), le rendement annuel composé après frais s’établit à −2,99 % pour les cours seuls et à −5,80 % avec les indicateurs historiques. Il atteint −7,60 % avec les données révisées aux mêmes dates. Les sociétés sont pondérées selon leur capitalisation et nous conservons la graine 123. L’estimation reste annuelle, alors que le [protocole portant sur les périodes suivantes](PROTOCOLE_HORS_PERIODE.md) fixe les modèles une seule fois.

## Vérifications et reproduction

La plus forte hausse quotidienne de mars 2020 s’établit à 7,29 % pour les produits pharmaceutiques et le commerce de détail. Nous conservons la précision des données quotidiennes, soit 0,01 point de pourcentage, pour que ces deux observations reçoivent le même rang.

Nous avons également [composé directement les rendements des séances de détention](../results/tables/survie_secteurs_direct.csv) pour comparer ce calcul au quotient des indices cumulés. L’écart maximal entre les deux rendements à prévoir est inférieur à 2 × 10⁻¹⁵. Ces écarts d’arrondi peuvent changer certaines divisions des arbres. Avec les indicateurs historiques, le rendement net annuel composé s’établit alors à −4,05 %, comparativement à −3,91 % dans le tableau.

Les [vérifications automatisées](../tests/test_survie.py) reprennent les dates, les valeurs manquantes, les ex æquo, les frais, les rendements composés, les R² et les statistiques de Newey et West. La [série mensuelle](../results/tables/survie_mensuel.csv) fournit les résultats agrégés des stratégies. Les cours et les rendements individuels des secteurs restent dans les fichiers téléchargés localement.

```bash
uv run python scripts/survie_fonds.py --download
uv run python scripts/survie.py --download
uv run python scripts/survie.py --delayed
uv run python scripts/survie.py --direct
uv run pytest tests/test_survie.py
```

La source sectorielle correspond à l’édition CRSP d’octobre 2026. Les deux programmes vérifient les empreintes des rendements sectoriels et des 36 relevés d’iShares. L’option `--new-vintage` inscrit les résultats dans `results/essai/` et conserve ceux de l’étude. L’analyse porte sur les secteurs américains. Pour mesurer directement le biais dans la sélection des actions des deux pays, il faudrait disposer des identifiants permanents, des dates d’admissibilité, des distributions et des valeurs de liquidation de chaque titre.
