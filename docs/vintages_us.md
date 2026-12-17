# Les révisions des indicateurs américains modifient-elles la sélection des actions ?

Au début de décembre 2013, de quel mois dataient les mises en chantier que nous pouvions retenir pour les États-Unis ? La réponse dépend du fichier que l’on utilise. Dans le millésime d’octobre 2013 de FRED-MD, nous pouvons calculer la variation du taux de chômage en septembre. Pour les mises en chantier, nous devons remonter au mois d’août.

Un **millésime** regroupe les valeurs des indicateurs économiques telles qu’elles figurent dans une édition datée de la base. D’une édition à l’autre, les organismes statistiques publient de nouvelles observations et peuvent modifier celles des mois antérieurs. [Croushore et Stark (2001)](https://www.sciencedirect.com/science/article/abs/pii/S0304407601000720) étudient comment ces révisions influencent la prévision économique. Nous reprenons cette distinction pour les rendements mensuels de 50 actions américaines.

## Quelles données le modèle reçoit-il chaque mois ?

Nous avons retenu 18 séries de la [base FRED-MD de McCracken et Ng](https://files.stlouisfed.org/files/htdocs/fred-databases/fredmd.pdf). Ce choix couvre plusieurs secteurs de l’économie et conserve les mêmes définitions de transformation durant la période étudiée. Il diffère des 126 séries de l’étude principale. Le tableau indique les transformations que nous avons appliquées à l’intérieur de chaque millésime.

| Transformation | Indicateurs |
|---|---|
| Différence entre deux mois consécutifs | Utilisation des capacités de production, taux de chômage, taux des fonds fédéraux et taux du Trésor à trois mois, cinq ans et dix ans |
| Logarithme du niveau | Mises en chantier et permis de construire |
| Variation mensuelle du logarithme | Revenu personnel réel, production industrielle, population active, emploi salarié non agricole, emploi manufacturier et [nombre de dollars canadiens par dollar américain](https://fred.stlouisfed.org/data/EXCAUS) |
| Différence entre deux variations mensuelles du logarithme | Agrégats monétaires M1 et M2, indice des prix à la consommation et indice des prix des dépenses de consommation personnelle |

Le [fichier de lecture](../src/memoire2/vintages_us.py) vérifie les codes de transformation et l’empreinte numérique des [archives de la Fed de Saint-Louis](https://www.stlouisfed.org/research/economists/mccracken/fred-databases). Jusqu’en décembre 2014, la Fed a reconstitué les millésimes à partir des fichiers historiques de Haver Analytics. La notice de la [première archive](https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/historical_fred-md.zip?sc_lang=en&hash=8A23C5FAF7A0D743A353D77DF4704028) précise que la date de mise à jour de Haver sert d’approximation à la date de diffusion. La [seconde archive](https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/historical-vintages-of-fred-md-2015-01-to-2025-12.zip) commence en janvier 2015, avec les éditions publiées par la Fed.

La Fed a annoncé le [millésime de juillet 2016 le 4 août](https://fred.stlouisfed.org/news/2016/08/fred-md-has-been-updated-11) et [celui de février 2017 le 3 mars](https://fred.stlouisfed.org/news/2017/03/fred-md-has-been-updated-15). Pour former le portefeuille au début du mois *t*, nous utilisons donc le fichier daté de *t* − 2. Sa dernière ligne décrit le mois *t* − 3. Ce délai laisse un mois complet pour la publication du fichier. Nous ne connaissons toutefois pas le jour exact de diffusion de chaque édition.

Lorsque les observations nécessaires au calcul manquent, nous retenons la dernière transformation complète dans le même fichier. La ligne ainsi construite reste inchangée lors des réestimations annuelles. Cette règle s’applique à chacune des 279 dates de formation, de février 2001 à avril 2024, y compris durant l’apprentissage.

Sur les 196 mois d’évaluation qui débutent en janvier 2008, le [calendrier américain](../results/tables/vintages_us_calendrier.csv) compte 3 528 observations économiques. Pour 84 d’entre elles, réparties sur 39 mois, il a fallu remonter au-delà de *t* − 3. Le revenu personnel réel et les prix des dépenses de consommation représentent 77 de ces 84 cas. Les autres concernent les mises en chantier et les permis de construire.

## Quelle part de l’écart provient des révisions ?

Nous avons comparé trois versions d’Extra Trees qui incluent les données économiques, puis une quatrième estimée à partir des cours seuls. Les données de juin 2024 nous servent à mesurer rétrospectivement l’effet du choix de l’édition.

| Données fournies à Extra Trees | Exemple pour le portefeuille de décembre 2013 |
|---|---|
| Millésimes historiques | Mises en chantier d’août et chômage de septembre, dans l’édition d’octobre 2013 |
| Valeurs révisées aux mêmes dates | Mêmes observations d’août et de septembre, dans l’édition de juin 2024 |
| Valeurs révisées avec un délai uniforme de deux mois | Mises en chantier et chômage d’octobre 2013, dans l’édition de juin 2024 |
| Cours seuls | Sept caractéristiques calculées à partir des cours disponibles avant décembre 2013 |

La comparaison des deux premières lignes conserve les mois de référence de chaque série. L’écart mesure l’effet du changement d’édition, y compris les révisions de méthode et d’arrondi éventuelles. Entre les deuxième et troisième lignes, nous modifions uniquement les mois de référence.

Pour chaque version, nous utilisons 300 arbres, au moins 50 observations par feuille et une fraction de variables de 0,3. Nous avons fixé ces paramètres sans les choisir à partir des données révisées. Chaque janvier, nous réestimons le modèle sur les rendements connus jusqu’au mois de novembre précédent. Les 18 séries sont résumées par huit composantes principales estimées durant l’apprentissage. Nous croisons les trois premières avec chacune des sept caractéristiques boursières.

## Quels résultats obtient-on pour les 9 800 rendements ?

Le [tableau des estimations](../results/tables/vintages_us.csv) présente les résultats pour deux tirages des arbres. Le R² mesure le gain de précision par rapport à une prévision de rendement nul. Le portefeuille achète les dix premiers titres et vend les dix derniers à découvert. Les coûts représentent 0,10 % du montant de chaque opération.

| Information utilisée | R², tirage 123 | Rendement annuel composé net, tirage 123 | R², tirage 124 | Rendement annuel composé net, tirage 124 |
|---|---:|---:|---:|---:|
| Millésimes historiques | −1,14 % | −4,87 % | −1,05 % | −4,12 % |
| Valeurs révisées aux mêmes dates | −2,04 % | −4,75 % | −1,64 % | −5,89 % |
| Valeurs révisées avec un délai uniforme de deux mois | −2,60 % | −5,37 % | −2,94 % | −6,15 % |
| Cours seuls | 1,12 % | 0,34 % | 1,14 % | 0,59 % |

Dans les deux tirages, Extra Trees obtient son R² le plus élevé avec les cours seuls. À dates d’observation identiques, le remplacement des données historiques par les valeurs de juin 2024 réduit la précision des prévisions.

Le rendement du portefeuille dépend également de l’ordre des titres dans le classement. D’après les valeurs non arrondies, les révisions aux mêmes dates augmentent le rendement annuel composé de 0,12 point de pourcentage pour le tirage 123. Elles le réduisent de 1,76 point pour le tirage 124.

Nous avons ensuite calculé chaque mois la différence de rendement net entre les deux portefeuilles, en retranchant celui des millésimes historiques. Pour le tirage 123, l’écart moyen s’établit à 0,008 point de pourcentage par mois. L’intervalle de confiance approximatif à 95 % va de −0,40 à 0,42 point. Pour le tirage 124, la moyenne est de −0,154 point et l’intervalle va de −0,66 à 0,35 point. Nous utilisons les [196 écarts mensuels appariés](../results/tables/vintages_us_mensuel.csv) et la [méthode de Newey et West](https://www.nber.org/papers/t0055) avec six retards.

Ces deux tirages portent sur les mêmes mois et les mêmes actions. Ils donnent une indication de la sensibilité au choix aléatoire des arbres. Les intervalles concernent les écarts mensuels moyens. Ils ne permettent pas de conclure que les révisions améliorent systématiquement la rentabilité. Le choix rétrospectif des 50 actions subsiste dans cette expérience.

## Reproduction et vérifications

Une fois les [cours du mémoire](ETUDE_DETAILLEE.md) disponibles dans `data/raw`, les commandes suivantes téléchargent les millésimes et reproduisent les résultats.

```bash
uv run python scripts/vintages_us.py --download --calendar
uv run python scripts/vintages_us_verify.py
uv run pytest tests/test_vintages_us.py
```

Le [second calcul](../scripts/vintages_us_verify.py) lit les fichiers complets et retrouve les observations selon les dates inscrites dans les lignes. Il calcule les variations à partir des rapports des niveaux. Sur 15 534 valeurs transformées, l’écart maximal avec la première méthode est d’environ 3,12 × 10⁻¹⁵. Ce contrôle comprend les 305 millésimes utilisés jusqu’en juin 2026 et les deux comparaisons révisées sur les 279 mois de l’étude des actions.

Dans les deux calendriers, une valeur de 1 indique une observation de *t* − 3, une valeur de 2 une observation de *t* − 4, et ainsi de suite. Le [second calendrier](../results/tables/vintages_us_calendrier_suite.csv) couvre les éditions requises pour le [prolongement sectoriel](PROTOCOLE_HORS_PERIODE.md). Il ne contient aucun rendement boursier.
