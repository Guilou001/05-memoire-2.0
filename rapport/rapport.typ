#set document(title: "L’apport des données macroéconomiques à la prévision des rendements boursiers", author: "Guillaume Vaudescal")
#set page(
  paper: "a4",
  margin: (x: 2.0cm, y: 1.95cm),
  numbering: "1 / 1",
  footer: context [
    #set text(size: 8pt, fill: luma(90))
    #grid(columns: (1fr, auto), align: (left, right),
      [Guillaume Vaudescal   /   Mémoire 2.0   /   Canada et États-Unis], [#counter(page).display("1 / 1", both: true)])
  ],
)
#set text(font: ("Helvetica", "Arial", "DejaVu Sans"), size: 10pt, lang: "fr")
#set par(justify: false, leading: 0.53em, spacing: 0.92em)
#set heading(numbering: none)
#show heading.where(level: 2): it => block(above: 1.6em, below: 0.8em, text(size: 14pt, fill: rgb("#123953"), it))
#show heading.where(level: 3): it => block(above: 1.2em, below: 0.6em, text(size: 11pt, fill: rgb("#123953"), it))
#show raw.where(block: true): it => block(
  fill: luma(246), inset: 8pt, radius: 3pt, width: 100%, text(size: 8.5pt, it))
#show raw.where(block: false): it => text(size: 9pt, fill: rgb("#1a3f66"), it)
#show quote.where(block: true): it => block(
  inset: (left: 10pt), stroke: (left: 1.5pt + luma(180)),
  text(style: "italic", fill: luma(45), it.body))
// la table NE DOIT PAS être enfermée dans un par() : Typst 0.15 la supprime alors
// entièrement, sans erreur. Le réglage se pose donc dans la portée du bloc.
#show table: it => block(above: 1.1em, below: 1.1em,
  [#set par(justify: false); #text(size: 8.8pt, it)])
#show figure: it => block(above: 0.9em, below: 0.9em, it)
#show figure.caption: it => text(size: 8.5pt, fill: luma(70), it)
#show link: it => text(fill: rgb("#0072B2"), it)

#align(center)[
  #block(width: 100%)[
    #text(size: 18pt, fill: rgb("#142e45"), weight: "bold")[L’apport des données macroéconomiques à la prévision des rendements boursiers]
    #v(0.6em)
    #text(size: 10pt, fill: luma(70))[Guillaume Vaudescal · 2026-12-16 · #link("https://github.com/Guilou001/05-memoire-2.0")[Guilou001/05-memoire-2.0]]
  ]
]
#v(0.65em)
#line(length: 100%, stroke: 0.6pt + luma(190))
#v(0.4em)

*Mémoire 2.0 · Guillaume Vaudescal · Canada et États-Unis · Janvier 2008 à avril 2024*

#link("https://github.com/Guilou001/04-memoire-uqam-2024")[Mémoire de 2024] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/rapport/rapport.pdf")[Étude en PDF] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/ETUDE_DETAILLEE.md")[Méthodologie et vérifications] · #link("https://github.com/Guilou001/05-memoire-2.0/tree/main/results/tables/")[Tableaux de résultats]

Dans quelle mesure les données sur l’emploi, les prix et les taux d’intérêt nous permettent-elles de mieux prévoir les rendements des actions, lorsque l’on connaît déjà l’évolution de leurs cours ? Et lorsque les prévisions s’améliorent, est-ce que les portefeuilles constitués à partir de celles-ci rapportent davantage après les coûts de transaction ?

Pour répondre à ces questions, nous avons estimé chacun des sept modèles une première fois à partir des cours boursiers, puis une seconde fois en y ajoutant les données économiques du pays. Nous avons conservé les mêmes titres et les mêmes mois dans les deux exercices.

*L’ajout des données macroéconomiques réduit l’erreur de prévision pour quatre modèles sur sept au Canada et un sur sept aux États-Unis.* Au Canada, cette amélioration est la plus marquée pour Extra Trees, un modèle qui combine les prévisions de plusieurs arbres de décision. Toutefois, le portefeuille associé à ce modèle perd 1,36 % par année après frais.

== De la question du mémoire à la présente étude

Dans le #link("https://github.com/Guilou001/04-memoire-uqam-2024/blob/main/reports/Vaudescal_2024_memoire_UQAM.pdf#page=61")[mémoire de maîtrise déposé à l’UQAM en 2024], nous avions étudié les variables qui contribuaient le plus aux prévisions. Toutefois, pour mesurer l’apport des données économiques, il restait à vérifier ce que le même modèle aurait prévu en leur absence.

Les travaux de #link("https://academic.oup.com/rfs/article/33/5/2223/5758276")[Gu, Kelly et Xiu (2020)] soulignent notamment le rôle des tendances de prix et de la volatilité dans la prévision des rendements américains. Au Canada, #link("https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5349068")[Attig et Attig (2025)] trouvent que la prévisibilité des primes de risque se concentre notamment parmi les petites capitalisations et les titres de valeur.

D’autre part, #link("https://si-cheng.net/wp-content/uploads/2023/05/2023-ms-avramov_cheng_metzker-machine-learning-vs.-economic-restrictions.pdf")[Avramov, Cheng et Metzker (2023)] montrent à quel point la sélection des entreprises et le coût des opérations influencent la rentabilité des stratégies. La dernière proposition du mémoire portait justement sur cette question.

#quote(block: true)[Enfin, on pourrait intégrer des coûts de transaction pour un réalisme accru de nos stratégies.]

Nous avons donc repris le cas canadien en distinguant la précision des rendements prévus, le classement des actions et la rentabilité des portefeuilles. La comparaison avec les États-Unis permet d’examiner si les mêmes résultats se retrouvent dans un deuxième marché.

L’#link("https://github.com/Guilou001/04-memoire-uqam-2024/blob/main/docs/AUDIT_2026-12-16.md")[audit du mémoire] a également montré que le rendement prévu portait sur le mois écoulé et que le programme additionnait les rendements des titres achetés et vendus. Nous avons donc redéfini les dates de détention et le calcul des positions courtes.

#pagebreak()
== Quelles informations sont disponibles au moment de la prévision ?

Prenons le mois de juin 2020 aux États-Unis. Pour classer les actions, nous utilisons les cours observés jusqu’à la dernière séance de mai et les données économiques d’avril. Nous achetons et vendons les titres à la clôture du 1er juin. Le rendement que nous cherchons à prévoir est celui du 1er juin au 1er juillet.

Dans la version précédente, deux taux d’intérêt manquants en avril faisaient disparaître tout le mois de juin du test américain. En reprenant la dernière observation disponible de chacune de ces deux séries, nous conservons les 50 titres ce mois-là. Nous obtenons ainsi *196 mois et 9 800 rendements par pays*.

Nous avons retenu sept caractéristiques calculées à partir des cours. Elles décrivent les rendements passés, leur volatilité, c’est-à-dire l’ampleur de leurs variations, et la plus forte hausse quotidienne du dernier mois. Le momentum mesure ici le rendement cumulé sur onze mois en excluant le mois le plus récent.

Nous y ajoutons ensuite les indicateurs de la #link("https://www.stevanovic.uqam.ca/DS_LCMD.html")[base canadienne LCDMA] ou de la #link("https://www.stlouisfed.org/research/economists/mccracken/fred-databases")[base américaine FRED-MD]. Plusieurs séries évoluant de manière semblable, nous les résumons par huit composantes principales. Chacune combine les indicateurs de manière à rendre compte d’une partie de leurs variations communes.

Nous avons choisi les réglages de chaque modèle sur une période de validation qui se termine en novembre 2007. À compter de janvier 2008, nous avons réestimé les modèles chaque année, en utilisant exclusivement les rendements dont on connaissait déjà la valeur.

Les données économiques ont fait l’objet de révisions. Le délai de deux mois constitue une hypothèse commune aux deux pays. On parle donc d’une simulation en *pseudo-temps réel*, puisque les valeurs dont disposait le gestionnaire à chacune des dates ne sont pas toutes observables dans nos fichiers.

== Comment les sept modèles se distinguent-ils ?

Un même indicateur peut avoir un effet différent sur le rendement prévu selon la situation économique. Par exemple, une hausse récente du prix d’une action est-elle suivie d’une nouvelle hausse lorsque les taux d’intérêt augmentent ? Observe-t-on le même résultat lorsque les taux diminuent ?

Nous avons d’abord estimé deux régressions linéaires. Ridge limite l’ampleur des coefficients afin de réduire la sensibilité des prévisions à l’échantillon choisi. Elastic Net peut également ramener certains coefficients à zéro. En combinant les caractéristiques des titres aux composantes économiques, nous permettons à la relation estimée de varier selon la conjoncture.

Un arbre de décision répartit les observations en groupes à partir de seuils, par exemple selon la volatilité des actions. La forêt aléatoire fait la moyenne des prévisions d’arbres estimés sur différents échantillons. Extra Trees introduit également une part de hasard dans le choix des seuils. Le modèle de gradient boosting construit ses arbres successivement afin de réduire les erreurs des arbres précédents.

Enfin, le réseau de neurones apprend des combinaisons non linéaires des variables, alors que la version non linéaire de Ridge repose sur des transformations tirées au hasard avant l’estimation.

Pour constituer un huitième portefeuille, nous avons ramené les prévisions des sept modèles à une même échelle chaque mois, puis nous en avons fait la moyenne. Le résultat sert à classer les titres. Il n’est plus exprimé en taux de rendement, ce qui explique son absence du graphique suivant.

#pagebreak()
== Les prévisions sont-elles plus précises avec les données économiques ?

Pour évaluer les prévisions sur les mois réservés au test, nous avons calculé le coefficient de détermination hors échantillon (R²). Il mesure la réduction des erreurs au carré obtenue par rapport à une prévision de rendement nul. Un R² de 1 % signifie que la somme de ces erreurs a diminué de 1 %.

Cette référence diffère de la moyenne historique utilisée dans le mémoire. Ici, nous regroupons également les erreurs de tous les titres avant de calculer le coefficient. Les valeurs des deux études ne sont donc pas directement comparables.

#figure(image("../results/figures/comparaison_macro.png", width: 100%), numbering: none, caption: [Variation du R² après ajout des données macroéconomiques. Quatre améliorations au Canada et une aux États-Unis parmi les sept modèles.])

Au Canada, on observe que le R² d’Extra Trees passe de 0,62 % avec les cours seuls à 1,41 % lorsque l’on ajoute les indicateurs économiques.

Aux États-Unis, le seul gain concerne la régression Ridge non linéaire. Son R² passe de 1,08 % à 1,25 %. Pour le réseau de neurones, l’erreur augmente sensiblement dans les deux pays. Les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/comparaison_macro_canada.csv")[résultats canadiens] et #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/comparaison_macro_usa.csv")[américains] permettent de comparer séparément chaque modèle.

== Le modèle distingue-t-il les titres qui feront mieux que les autres ?

Supposons que nous attribuions à chacune des 50 actions la moyenne des 50 rendements prévus pour le mois. Nous conservons ainsi ce que le modèle prévoit en moyenne pour le marché étudié. Toutefois, il devient impossible de classer les actions entre elles.

Nous avons refait ce calcul chaque mois, sans modifier les rendements réalisés. Le tableau présente le R² du modèle qui minimise les erreurs dans chaque pays lorsque les données économiques sont incluses.

#table(
  columns: (1fr, 28mm, 37mm),
  stroke: (x, y) => if y == 0 { (bottom: 0.6pt) } else { none },
  align: (left, right, right),
  fill: (x, y) => if y == 0 { rgb("#e3eef4") } else if calc.even(y) { rgb("#f4f8fa") },
  inset: 5pt,
    [*Modèle et marché*],
    [*Prévision par titre*],
    [*Même prévision pour les 50 titres*],
    [Extra Trees au Canada],
    [1,411 %],
    [1,406 %],
    [Ridge non linéaire aux États-Unis],
    [1,250 %],
    [1,306 %],
)

Au Canada, le R² diminue de seulement 0,006 point de pourcentage, d’après les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/placebo.csv")[valeurs non arrondies]. Aux États-Unis, il augmente lorsque l’on retire les différences entre les prévisions individuelles. La précision du rendement moyen explique ainsi une grande partie des résultats de ces deux modèles.

On peut également comparer le classement prévu à celui des rendements réalisés. La corrélation de rang de Spearman vaut 1 si les classements sont identiques et −1 si l’un est l’inverse de l’autre. Pour Extra Trees au Canada, sa moyenne mensuelle est de 0,0007, soit une association presque nulle entre les deux classements.

#pagebreak()
== Que reste-t-il du rendement après les coûts de transaction ?

Chaque mois, nous achetons les dix actions dont le rendement prévu est le plus élevé et nous vendons à découvert les dix dernières. Une vente à découvert consiste à emprunter un titre et à le vendre avant de le racheter. Une hausse du prix du titre vendu occasionne donc une perte.

Lorsque plusieurs titres arrivent à égalité au seuil de sélection, nous répartissons le montant disponible à parts égales entre eux. Si tous les titres obtiennent la même prévision, le portefeuille ne prend aucune position.

Au coût de 0,10 % par montant négocié, acheter 100 \$ de titres et en vendre 100 \$ coûte 0,20 \$. Les mois suivants, nous tenons compte de l’évolution du prix de chaque titre avant de calculer le montant à acheter ou à vendre.

#figure(image("../results/figures/presentation.png", width: 100%), numbering: none, caption: [Rendements annuels composés avant et après frais des sept modèles, de leur combinaison et des deux portefeuilles de référence.])

Au Canada, la forêt aléatoire obtient le rendement net le plus élevé des stratégies estimées avec les indicateurs économiques. Son rendement annuel composé passe de *4,52 % avant frais à 0,92 % après frais*. En effet, pour 100 \$ de capital, ce portefeuille négocie en moyenne près de 292 \$ de titres par mois, achats et ventes compris.

Sans les variables économiques, cette même méthode perdait 6,39 % par année après frais. L’écart observé est important. Toutefois, la moyenne des écarts mensuels ne représente que 1,42 fois son erreur type, une mesure de l’incertitude de cette estimation. L’écart reste donc imprécis.

#pagebreak()
== Évolution des portefeuilles au Canada

Afin de comparer les stratégies qui achètent et vendent à découvert, nous avons également constitué un portefeuille qui classe les actions selon leur momentum divisé par leur volatilité. Cette règle mécanique permet de maintenir le même nombre de titres de chaque côté sans avoir à estimer de modèle.

Nous retenons également un portefeuille équipondéré, comme le proposent #link("https://academic.oup.com/rfs/article-abstract/22/5/1915/1592901")[DeMiguel, Garlappi et Uppal (2009)]. Nous y investissons 2 % du capital dans chacune des 50 actions et ramenons les poids à 2 % tous les mois. Les deux références paient les mêmes frais par dollar négocié que les stratégies étudiées.

#figure(image("../results/figures/richesse_nette_canada.png", width: 100%), numbering: none, caption: [Au Canada, 100 dollars canadiens investis le 2 janvier 2008 donnent 116,09 dollars avec la forêt aléatoire et 576,32 dollars avec le portefeuille équipondéré au 1er mai 2024.])

On constate que la forêt aléatoire rapporte davantage que la règle fondée sur le momentum et la volatilité (0,92 % comparativement à −5,74 % par année). Toutefois, le portefeuille équipondéré rapporte 11,32 % par année. Celui-ci demeure entièrement investi à la hausse. Il bénéficie donc davantage d’une appréciation générale des actions.

#pagebreak()
== Évolution des portefeuilles aux États-Unis

Aux États-Unis, aucune des stratégies qui prennent des positions à partir des données économiques et financières ne dégage un rendement composé positif après frais. Extra Trees obtient le meilleur résultat parmi les stratégies actives (−1,74 % par année), comparativement à 0,34 % avec les cours seuls.

#figure(image("../results/figures/richesse_nette_usa.png", width: 100%), numbering: none, caption: [Évolution de 100 dollars américains du 2 janvier 2008 au 1er mai 2024. Extra Trees termine à 75,06 dollars et le portefeuille équipondéré à 522,77 dollars.])

Le cas d’Elastic Net mérite une précision. Aux États-Unis, ce modèle attribue la même prévision à toutes les actions, mois après mois. Au Canada, il ne prend des positions que pendant 24 des 196 mois. Dans le portefeuille américain, le capital demeure à 100 \$ US puisque nous supposons que les liquidités ne rapportent aucun intérêt.

Le portefeuille équipondéré rapporte 10,66 % par année. L’écart avec les stratégies longues et courtes ne mesure pas à lui seul la contribution du modèle, puisque les portefeuilles diffèrent également par leur exposition aux variations du marché.

#pagebreak()
== Les résultats se maintiennent-ils d’une période à l’autre ?

Lorsque l’on compare plusieurs stratégies, l’une peut arriver en tête sur une période simplement en raison des observations retenues. Nous avons donc comparé les rendements moyens à leur volatilité à l’aide du ratio de Sharpe, en supposant un taux sans risque nul.

Le ratio de Sharpe déflaté, proposé par #link("https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf")[Bailey et López de Prado (2014)], tient compte du nombre de stratégies comparées et de la dispersion de leurs résultats. Nous avons retenu les sept stratégies pour lesquelles le ratio pouvait être calculé sur toutes les divisions de l’échantillon. Elastic Net demeure dans les tableaux de rendement.

#figure(image("../results/figures/dsr_par_modele.png", width: 100%), numbering: none, caption: [Rapport entre le rendement et le risque des sept stratégies comparables. Le meilleur ratio canadien est de 0,15, sous le seuil estimé de 0,218.])

Au Canada, le meilleur ratio annualisé est celui de la forêt aléatoire (0,148). Il est inférieur au seuil estimé pour sept stratégies (0,218). Aux États-Unis, les sept ratios sont négatifs.

Nous avons également partagé la période d’évaluation en huit blocs successifs. Pour chacune des 70 façons d’en retenir quatre, nous avons choisi la stratégie ayant le meilleur ratio sur ces quatre blocs. Nous avons ensuite vérifié son classement sur les quatre autres.

La stratégie retenue se situe sous la médiane dans #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/partitions_canada.csv")[59 cas sur 70 au Canada] et #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/partitions_usa.csv")[38 cas sur 70 aux États-Unis]. Ces comparaisons portent sur les mêmes mois répartis différemment. Elles renseignent sur l’instabilité du classement et ne constituent pas 70 expériences indépendantes.

#pagebreak()
== Résultats complémentaires par sous-période

Dans un exercice distinct, nous avons réestimé les modèles en excluant deux périodes à la fois, puis treize mois de part et d’autre. Certaines observations d’entraînement sont alors postérieures à la période étudiée. Ces résultats servent uniquement à apprécier la sensibilité au choix des périodes.

#figure(image("../results/figures/cpcv_canada.png", width: 100%), numbering: none, caption: [Canada. Ratio de Sharpe moyen de chaque modèle pour les huit blocs, selon les 28 paires de blocs retenues pour la validation.])

#figure(image("../results/figures/cpcv_usa.png", width: 100%), numbering: none, caption: [États-Unis. Ratios par bloc de validation. Une case sans valeur correspond à une volatilité nulle sur tous les essais disponibles pour le bloc.])

#pagebreak()
== Portée des résultats

Dans les deux marchés étudiés, prévoir le rendement moyen des actions et déterminer lesquelles feront mieux que les autres donnent lieu à des résultats différents. Au Canada, l’ajout des variables économiques améliore les prévisions d’Extra Trees. Toutefois, la précision du modèle change très peu lorsque l’on attribue la même prévision à chaque titre.

Notre échantillon est constitué de sociétés encore présentes lors de la sélection. Ce biais de survie limite la portée des résultats, puisque les titres retirés de la cote au cours de la période ne sont pas représentés de façon systématique. De plus, nous avons supposé des frais uniformes et exclu les coûts d’emprunt des titres.

Les corrections ont été apportées après une première analyse de la période de 2008 à 2024. Bien que les estimations suivent l’ordre chronologique, cette période était déjà connue au moment de la révision. Une confirmation indépendante demanderait de conserver les règles actuelles et de les appliquer à de nouvelles observations.

== Reproduire les résultats

Les #link("https://github.com/Guilou001/05-memoire-2.0/tree/main/results/")[données de validation, prévisions et rendements mensuels] permettent de vérifier les chiffres et de produire les sept graphiques sans télécharger les cours. Avec Python 3.12 et #link("https://docs.astral.sh/uv/")[uv], on peut procéder de la façon suivante.

#raw("uv sync --locked --all-extras\nuv run pytest\nuv run python scripts/placebo.py\nuv run m2 figures --country both", block: true, lang: "bash")

Le #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/ETUDE_DETAILLEE.md")[protocole détaillé] précise comment obtenir les données brutes et réestimer les modèles. Les tableaux présentent séparément les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/walk_forward_canada.csv")[résultats canadiens] et #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/walk_forward_usa.csv")[américains].

== English summary

We compare seven stock return models using price histories alone and then adding domestic economic indicators. Over 196 monthly holding periods, the additional indicators reduce squared forecast errors for four models in Canada and one in the United States.

For Canadian Extra Trees, replacing every stock forecast with the monthly average forecast reduces the out-of-sample R² from 1.411% to 1.406%. The strategy loses 1.36% annually after transaction costs. The distinction between forecasting the average return and ranking individual stocks matters for portfolio construction. The study uses revised economic series and fixed samples of surviving stocks.

Guillaume Vaudescal, _Mémoire 2.0_, prolongement du mémoire de maîtrise en économique déposé à l’UQAM en décembre 2024. Thomas Vaudescal a conçu l’infrastructure du programme initial de 2024. #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/LICENSE")[Licence du code] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/CITATION.cff")[Citer le projet].
