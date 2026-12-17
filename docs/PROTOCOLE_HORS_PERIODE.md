# Les indicateurs économiques améliorent-ils les prévisions sectorielles américaines ?

**Protocole du 16 décembre 2026, fixé avant le calcul des résultats de la période complémentaire dans cette étude.** Les deux fenêtres et les paramètres sont consignés dans [le fichier de spécification](protocole.json). Les rendements de la première fenêtre sont déjà publics. Seule la seconde porte sur des observations futures.

**Précision du calendrier avant la première estimation de la période complémentaire.** La Fed de Saint-Louis a annoncé le [millésime de juillet 2016 le 4 août](https://fred.stlouisfed.org/news/2016/08/fred-md-has-been-updated-11). Le mois indiqué sur le fichier ne suffit donc pas à déterminer sa date de publication. Nous décalons le millésime de t−1 à t−2 sur les deux fenêtres et durant l’apprentissage. Le mois d’observation le plus récent est alors t−3. Ce délai prudent reste une hypothèse pour le passé. À compter de 2027, le fichier doit avoir été effectivement obtenu avant le mois de décision. [Spécification initiale](https://github.com/Guilou001/05-memoire-2.0/commit/03d7dd4be6fddc6776441673dea2db76a81f40e6).

## Deux périodes distinctes

1. **Prolongement historique** de juillet 2024 à juin 2026, soit deux cycles annuels de composition des secteurs. La première position intervient après le 1er mai 2024, date de valorisation finale de la dernière position de l’étude principale. Nous calculerons tous les résultats des 24 mois, sans sélectionner un modèle à partir de ces résultats.
2. **Évaluation prospective** de janvier 2027 à décembre 2029, soit 36 observations mensuelles. La dernière position échoit à la première clôture de janvier 2030. Il faut conserver les prévisions avant la première séance de chaque mois, sans les remplacer ni adapter les paramètres. Une prévision absente ou datée après le début de son mois invalide le test prospectif complet. Les mois manquants ne seront pas reconstitués après coup.

## Population, prévisions et calendrier

Les [49 portefeuilles sectoriels américains de Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_49_ind_port.html) sont pondérés par la capitalisation et reconstitués chaque année. On conserve tous les secteurs. On compose les rendements journaliers depuis janvier 2000. La variable à prévoir est le rendement entre les premières clôtures de deux mois consécutifs. Aucun titre individuel ne sera sélectionné à partir des sociétés encore cotées en 2026.

La bibliothèque sectorielle est diffusée avec retard. Pour la position du mois t, les sept caractéristiques boursières de l’étude sont calculées avec les cours arrêtés à la fin du mois t−4. Les 18 indicateurs américains proviennent du millésime historique FRED-MD du mois t−2, avec les transformations et les dates d’observation de l’expérience sur les millésimes. Si le millésime requis manque au moment de produire une prévision prospective, il faut déclarer le mois indisponible. Les deux sources sont des séries de recherche dont les historiques peuvent changer.

Nous retenons Extra Trees avec et sans données économiques. Les deux versions utilisent 300 arbres, au moins 50 observations par feuille, une fraction de variables de 0,3 et la graine 123. La version économique comprend huit composantes principales et les interactions avec les trois premières. On estime une seule fois sur les mois admissibles jusqu’à avril 2024 inclus, avec le même retard de quatre mois pour les caractéristiques boursières. Le premier mois de formation est mai 2001. Aucun réentraînement. Les données d’apprentissage sectorielles sont celles de l’édition CRSP d’octobre 2026, ce qui limite le premier exercice à une évaluation rétrospective.

## Critère principal et incertitude

Pour chaque mois, nous calculons la moyenne sur les 49 secteurs des écarts de prévision au carré de la version boursière, diminuée de celle de la version économique. Une valeur positive favorise les indicateurs économiques. La seule hypothèse principale porte sur la moyenne de ces différences pendant les 36 mois futurs. Nous ne conclurons à une amélioration que si la borne inférieure de l’intervalle bilatéral à 95 % est strictement positive. Nous utilisons l’approximation normale et une variance de Newey et West avec trois retards mensuels et les poids de Bartlett, sans ajustement de petit échantillon. Avec 36 observations, l’incertitude demeure importante.

En complément, nous publions le R² par rapport à zéro, le rendement annuel composé avant et après frais, et la fréquence mensuelle des gains de précision. Les dix secteurs les mieux classés sont achetés et les dix derniers vendus à découvert. Les ex æquo se partagent les places disponibles. Chaque groupe représente une fois le capital. Les opérations coûtent 0,10 % du montant négocié, sur poids après variation des cours. On part de liquidités et on valorise avant liquidation finale, sans intérêt ni frais d’emprunt. Ces portefeuilles de recherche ne reproduisent pas des instruments directement négociables.

Le critère principal demeure inchangé quels que soient les résultats secondaires ou ceux de la période historique.

## Mise en œuvre et calendrier des résultats

L’[engagement sur le calendrier et les paramètres](https://github.com/Guilou001/05-memoire-2.0/commit/50621a01d56eb900ec09a9c4fb10a195a98334cf) précède le calcul du prolongement historique dans cette étude. Les [98 prévisions de janvier 2027](../results/prospectif/2027-01.json) ont été [enregistrées en décembre 2026](https://github.com/Guilou001/05-memoire-2.0/commit/35645acefc7351290c003951171b217f0ee8a456). Elles utilisent les rendements sectoriels jusqu’au 30 septembre 2026 et [FRED-MD de novembre 2026](https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/monthly/2026-11-md.csv), soit des observations au plus tard en octobre. Le fichier contient les empreintes des deux sources, la date de création à Montréal et deux prévisions par secteur.

Depuis le dossier de travail qui conserve l’archive sectorielle initiale, la commande mensuelle est `uv run python scripts/hors_periode.py prevoir --download`. Elle télécharge les éditions du mois dans un dossier séparé, à partir des adresses publiques connues. Elle ne peut produire que le mois suivant et refuse d’écraser un enregistrement. Les prévisions doivent ensuite être horodatées dans le dépôt avant le début du mois. L’horloge locale seule ne constitue pas une preuve indépendante. Cette commande ne planifie aucune exécution et ne publie rien.

Après la sortie de la dernière position de décembre 2029, la commande `uv run python scripts/hors_periode.py evaluer --secteurs CHEMIN_ARCHIVE` requiert les 36 fichiers et les 37 premières clôtures mensuelles. Le contrôle des dates publiques des enregistrements reste nécessaire. Si un mois manque, on publiera le suivi partiel en le signalant comme tel.

## Prolongement historique et vérifications complémentaires

Les [résultats des 24 mois](../results/tables/hors_periode.csv) portent sur les positions de juillet 2024 à juin 2026. L’ajout des indicateurs réduit l’écart quadratique moyen 12 fois. En points de pourcentage au carré, le gain moyen vaut −0,72 et son [intervalle à 95 %](../results/tables/hors_periode_intervalle.csv) va de −5,32 à +3,88. Les CSV utilisent des rendements décimaux. Les écarts au carré sont donc multipliés par 10 000 pour cette présentation.

Les [contrôles de sensibilité](../results/tables/hors_periode_sensibilite.csv) ont été conçus après estimation. La dernière cible de l’apprentissage fixé en avril 2024 se termine le 1er mai. Si nous appliquons aussi le délai de quatre mois aux rendements réalisés disponibles au début de juillet, la dernière cible admissible est celle de février. Elle se termine en mars. L’estimation arrêtée en février fournit donc le contrôle le plus prudent pour cette fenêtre historique. Les deux dates se situent bien avant la première décision prospective.

| Dernière cible et traitement du rendement maximal | Cours seuls, net par an | Avec indicateurs, net par an |
|---|---:|---:|
| Avril 2024, protocole enregistré | 7,25 % | −0,64 % |
| Avril 2024, précision de la source | 7,38 % | −2,93 % |
| Février 2024, protocole de calcul initial | 3,42 % | 2,84 % |
| Février 2024, précision de la source | 3,07 % | 1,51 % |

En mars 2020, le rendement quotidien maximal publié pour les secteurs pharmaceutique et du commerce de détail est de 7,29 %. En recalculant ce rendement à partir des indices cumulés, les deux nombres diffèrent d’environ 2,2 × 10⁻¹⁴ point de pourcentage. Le classement distingue alors deux valeurs identiques à la précision publiée. Nous avons réestimé les modèles en arrondissant le maximum quotidien au centième de point de pourcentage. L’écart de rendement annuel change, ce qui illustre la sensibilité des arbres au rang d’une observation d’apprentissage.

Dans les quatre estimations, l’avantage moyen de précision reste négatif et l’intervalle contient zéro. Le protocole prospectif de janvier 2027 conserve la règle initiale. Aucune de ces variantes ne change les prévisions déjà enregistrées.
