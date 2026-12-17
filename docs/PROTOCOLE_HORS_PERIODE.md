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
