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

*Mémoire 2.0 · Guillaume Vaudescal · Canada et États-Unis · Étude historique et suivi prospectif*

#link("https://github.com/Guilou001/04-memoire-uqam-2024")[Mémoire de 2024] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/rapport/rapport.pdf")[Étude en PDF] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/EXPERIENCES.md")[Millésimes et choix des titres] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/PROTOCOLE_HORS_PERIODE.md")[Suivi 2027–2029] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/ETUDE_DETAILLEE.md")[Méthodologie et vérifications] · #link("https://github.com/Guilou001/05-memoire-2.0/tree/main/results/tables/")[Tableaux de résultats]

Lorsqu’on connaît l’évolution passée du cours d’une action, dans quelle mesure les données sur l’emploi, les prix et les taux d’intérêt nous permettent-elles de mieux prévoir son rendement ? L’ajout de ces données permet-il également de sélectionner les titres qui offriront les rendements les plus élevés le mois suivant ?

Nous avons estimé chacun des sept modèles une première fois à partir des cours boursiers, puis une seconde fois en y ajoutant les indicateurs économiques du pays. De janvier 2008 à avril 2024, nous avons suivi 50 actions par pays pendant 196 mois, soit *9 800 rendements mensuels par marché*.

Au Canada, l’ajout des données économiques améliore surtout les prévisions d’*Extra Trees*, un modèle qui combine les résultats de plusieurs arbres de décision. Or, si l’on attribue à chaque action la moyenne des 50 rendements prévus pour le mois, Extra Trees conserve presque toute sa précision.

Le classement des titres canadiens selon les rendements prévus par Extra Trees est très peu lié à celui des rendements réalisés. Le portefeuille constitué à partir de ces prévisions perd *1,36 % par année après frais*.

Nous avons ensuite repris la comparaison en tenant compte des dates de publication des données économiques et du renouvellement des entreprises cotées. Sur 49 secteurs américains, de juillet 2024 à juin 2026, les indicateurs améliorent la précision des prévisions d’Extra Trees *12 mois sur 24*.

== De la question du mémoire à la présente étude

Dans le #link("https://github.com/Guilou001/04-memoire-uqam-2024/blob/main/reports/Vaudescal_2024_memoire_UQAM.pdf#page=58")[mémoire de maîtrise déposé à l’UQAM en 2024], nous avions étudié les variables qui contribuaient le plus aux prévisions d’Hist Gradient Boosting. Au Canada, le cours le plus bas du mois et le cours de clôture de l’indice de Toronto occupaient les deux premiers rangs. Aux États-Unis, les prix à la production des biens finis arrivaient en tête.

Quelle précision aurait-on obtenue en utilisant uniquement les cours passés de chaque action ?

Les travaux de #link("https://academic.oup.com/rfs/article/33/5/2223/5758276")[Gu, Kelly et Xiu (2020)] soulignent le rôle des tendances de prix et de la volatilité dans la prévision des rendements américains. Au Canada, #link("https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5349068")[Attig et Attig (2025)] trouvent que la prévisibilité des primes de risque se concentre notamment parmi les petites capitalisations et les titres de valeur.

#link("https://si-cheng.net/wp-content/uploads/2023/05/2023-ms-avramov_cheng_metzker-machine-learning-vs.-economic-restrictions.pdf")[Avramov, Cheng et Metzker (2023)] montrent à quel point la sélection des entreprises et le coût des opérations influencent la rentabilité des stratégies. Nous évoquions également les coûts de transaction dans la #link("https://github.com/Guilou001/04-memoire-uqam-2024/blob/main/reports/Vaudescal_2024_memoire_UQAM.pdf#page=61")[conclusion du mémoire, p. 53].

#quote(block: true)[Enfin, on pourrait intégrer des coûts de transaction pour un réalisme accru de nos stratégies.]

Pour mesurer l’apport des indicateurs économiques, nous avons conservé les mêmes titres, les mêmes mois et les mêmes règles de sélection. Nous comparons ensuite, pour chaque modèle, les rendements obtenus après déduction des coûts de transaction.

#pagebreak()
== Quelles informations sont disponibles au moment de la prévision ?

Pour le mois de juin 2020 aux États-Unis, nous disposons des cours observés jusqu’à la dernière séance de mai. Nous retenons les indicateurs économiques d’avril. Le portefeuille est constitué à la clôture du 1er juin. Le rendement à prévoir est celui que le gestionnaire obtiendrait en détenant chaque action jusqu’à la clôture du 1er juillet.

Nous avons calculé les rendements sur un, trois et six mois, ainsi que le *momentum*, soit le rendement cumulé sur les onze mois précédant le dernier mois. Nous mesurons aussi la volatilité, c’est-à-dire la dispersion des rendements, sur deux horizons. Nous utilisons les rendements quotidiens du dernier mois et les rendements mensuels de la dernière année. Le rendement quotidien maximal du mois complète les sept caractéristiques de chaque titre.

Nous ajoutons les 410 séries de la #link("https://www.stevanovic.uqam.ca/DS_LCMD.html")[base canadienne LCDMA] ou les 126 séries de la #link("https://www.stlouisfed.org/research/economists/mccracken/fred-databases")[base américaine FRED-MD]. Plusieurs indicateurs évoluent de façon semblable. L’*analyse en composantes principales* permet de les résumer en huit variables qui rendent compte d’une partie de leurs fluctuations communes.

Chaque mois, ces huit composantes ont la même valeur pour les 50 titres d’un pays. Pour tenir compte de la réaction propre à chaque titre, nous multiplions chacune de ses sept caractéristiques par chacune des trois premières composantes. La relation entre le momentum et le rendement prévu peut ainsi varier selon la conjoncture.

Pour chaque modèle, nous avons choisi les paramètres des deux versions séparément. La période de validation utilisée à cette fin se termine en novembre 2007. À compter de janvier 2008, nous avons réestimé les modèles chaque année, en utilisant exclusivement les rendements dont on connaissait déjà la valeur.

Nous supposons un délai de publication de deux mois. Puisque les séries économiques ont été révisées, les valeurs de nos fichiers peuvent différer de celles que le gestionnaire connaissait à l’époque. Il s’agit d’une simulation en *pseudo-temps réel*.

== Comment les sept modèles se distinguent-ils ?

Nous avons d’abord estimé deux régressions linéaires. *Ridge* limite l’ampleur des coefficients pour réduire la sensibilité des prévisions à l’échantillon choisi. *Elastic Net* peut également ramener certains coefficients à zéro et ainsi écarter des variables de la prévision.

Un arbre de décision regroupe les observations à partir de seuils appliqués, par exemple, à la volatilité des actions. La *forêt aléatoire* fait la moyenne des prévisions d’arbres estimés sur différents échantillons. *Extra Trees* introduit également une part de hasard dans le choix des seuils. *Hist Gradient Boosting* regroupe les valeurs en intervalles et construit ses arbres successivement, en tenant compte des écarts de prévision précédents.

Le *perceptron multicouche* est un réseau de neurones qui apprend à combiner les variables de façon non linéaire. Pour la *régression Ridge non linéaire*, nous appliquons d’abord aux données des transformations de Fourier dont les paramètres sont tirés au hasard. Nous estimons ensuite les coefficients de Ridge sur les variables transformées.

Enfin, pour constituer un huitième portefeuille, nous ramenons chaque mois les prévisions des sept modèles à une même échelle et nous en faisons la moyenne. Ce score permet de classer les titres. Seuls les sept modèles individuels fournissent une prévision exprimée en taux de rendement.

#pagebreak()
== Les prévisions sont-elles plus précises avec les données économiques ?

Le *coefficient de détermination hors échantillon (R²)* mesure le gain de précision par rapport à une prévision de rendement nul. Un R² de 1 % signifie que la somme des écarts au carré entre les prévisions et les rendements réalisés diminue de 1 %.

Dans le mémoire de 2024, nous calculions un R² par titre en prenant pour référence sa moyenne historique. Ici, le calcul porte sur les 9 800 rendements de chaque pays.

#figure(image("../results/figures/comparaison_macro.png", width: 100%), numbering: none, caption: [Variation du R² après ajout des données macroéconomiques. Quatre améliorations au Canada et une aux États-Unis parmi les sept modèles.])

Au #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/comparaison_macro_canada.csv")[Canada], l’ajout des indicateurs économiques augmente le R² d’*Extra Trees*, de la *forêt aléatoire*, d’*Elastic Net* et de *Ridge non linéaire*. L’augmentation la plus marquée est celle d’Extra Trees, dont le R² passe de 0,62 % à 1,41 %.

Aux #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/comparaison_macro_usa.csv")[États-Unis], seule la régression *Ridge non linéaire* obtient un R² plus élevé avec les indicateurs économiques. Celui-ci passe de 1,08 % à 1,25 %. Pour la version linéaire de Ridge, il passe de 1,14 % à −13,13 %.

== Le modèle distingue-t-il les titres qui feront mieux que les autres ?

Pour isoler la contribution du classement, nous avons remplacé chaque mois les 50 prévisions individuelles par leur moyenne. Le rendement moyen prévu pour le mois demeure ainsi le même, mais les 50 titres sont à égalité.

Avec les indicateurs économiques, Extra Trees obtient le R² le plus élevé au Canada et Ridge non linéaire, aux États-Unis.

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

D’après les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/placebo.csv")[valeurs non arrondies], le R² d’Extra Trees diminue de 0,006 point de pourcentage au Canada. Celui de Ridge non linéaire augmente de 0,057 point aux États-Unis. Les deux modèles conservent donc l’essentiel de leur précision lorsque les titres reçoivent la même prévision.

La *corrélation de rang de Spearman* compare le classement prévu des titres à celui des rendements réalisés. Elle vaut 1 si les classements sont identiques et −1 s’ils sont inversés. Pour Extra Trees au Canada, sa moyenne mensuelle de 0,0007 indique une relation presque nulle entre les deux classements.

#pagebreak()
== Que reste-t-il du rendement après les coûts de transaction ?

Chaque mois, nous achetons les dix actions dont le rendement prévu est le plus élevé et nous vendons à découvert les dix dernières. Une vente à découvert consiste à emprunter un titre et à le vendre avant de le racheter. Une hausse du prix du titre vendu occasionne donc une perte.

Lorsque plusieurs titres arrivent à égalité au seuil de sélection, nous répartissons le montant disponible à parts égales entre eux. Si tous les titres obtiennent la même prévision, le portefeuille ne prend aucune position.

Au taux de 0,10 % du montant négocié, acheter 100 \$ de titres et en vendre 100 \$ coûte 0,20 \$. Les mois suivants, nous tenons compte de l’évolution du prix de chaque titre avant de calculer le montant à acheter ou à vendre.

#figure(image("../results/figures/presentation.png", width: 100%), numbering: none, caption: [Rendements annuels composés avant et après frais des sept modèles, de leur combinaison et des deux portefeuilles de référence.])

Au Canada, parmi les stratégies qui utilisent les indicateurs économiques, le portefeuille de la *forêt aléatoire* affiche le rendement annuel composé après frais le plus élevé. Ce taux correspond au rendement annuel constant qui procurerait la même valeur finale. Il passe de *4,52 % avant frais à 0,92 % après frais*.

Pour chaque tranche de 100 \$ de capital, les achats et les ventes de la forêt aléatoire totalisent en moyenne 291,70 \$ par mois et occasionnent des frais de 0,29 \$.

Avec les cours seuls, le portefeuille de la forêt aléatoire perd 6,39 % par année après frais. D’un mois à l’autre, l’avantage moyen de la version qui inclut les données économiques est de 0,67 point de pourcentage. L’erreur type de cette moyenne, estimée selon la #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/ETUDE_DETAILLEE.md")[méthode de Newey et West], est de 0,47 point. On ne peut donc exclure un écart moyen nul au seuil de 5 %.

#pagebreak()
== À partir de quel tarif les coûts absorbent-ils le rendement du portefeuille ?

#link("https://research.cbs.dk/en/publications/machine-learning-and-the-implementable-efficient-frontier-2/")[Jensen, Kelly, Malamud et Pedersen (2026)] tiennent compte des coûts dès la sélection des positions. Nous avons conservé les prévisions et les règles de classement de l’étude pour examiner la sensibilité du rendement à 41 hypothèses de frais. Un point de base représente 0,01 % du montant négocié.

#figure(image("../results/figures/couts_canada.png", width: 100%), numbering: none, caption: [Rendement annuel composé après frais au Canada selon le coût de chaque achat et de chaque vente.])

Au Canada, le rendement annuel composé de la forêt aléatoire demeure positif à 12,5 points de base et devient négatif à 13. Pour Extra Trees, le changement de signe intervient entre 5,5 et 6 points de base. Au tarif de 10 points de base retenu dans l’étude, le rendement brut d’Extra Trees de 1,74 % devient une perte annuelle de 1,36 %.

Le #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/frais.csv")[tableau des simulations] reprend les huit stratégies de chaque pays, avec et sans données économiques. Nous avons recalculé les montants négociés à chaque tarif, puisque les frais payés au cours des mois précédents modifient la valeur du portefeuille.

#pagebreak()
== Évolution des portefeuilles au Canada

Afin de comparer les stratégies qui achètent et vendent à découvert, nous avons également constitué un portefeuille qui classe les actions selon leur momentum divisé par leur volatilité. Cette règle mécanique permet de maintenir le même nombre de titres de chaque côté sans avoir à estimer de modèle.

Nous retenons également un portefeuille équipondéré, comme le proposent #link("https://academic.oup.com/rfs/article-abstract/22/5/1915/1592901")[DeMiguel, Garlappi et Uppal (2009)]. Nous y investissons 2 % du capital dans chacune des 50 actions et ramenons les poids à 2 % tous les mois. Les deux références paient les mêmes frais par dollar négocié que les stratégies étudiées.

#figure(image("../results/figures/richesse_nette_canada.png", width: 100%), numbering: none, caption: [Au Canada, 100 dollars canadiens investis le 2 janvier 2008 donnent 116,09 dollars avec la forêt aléatoire et 576,32 dollars avec le portefeuille équipondéré au 1er mai 2024.])

Pour dix achats et dix ventes à découvert, le rendement annuel composé après frais s’établit à 0,92 % pour la forêt aléatoire et à −5,74 % pour le portefeuille fondé sur le momentum et la volatilité.

Le portefeuille équipondéré rapporte 11,32 % par année. Il profite d’une hausse générale des cours sur l’ensemble de ses positions. Dans le portefeuille de la forêt aléatoire, une telle hausse favorise les titres achetés et occasionne des pertes sur les titres vendus à découvert.

#pagebreak()
== Évolution des portefeuilles aux États-Unis

Aux États-Unis, *Extra Trees* obtient le rendement annuel composé le plus élevé parmi les stratégies qui utilisent les données économiques et prennent position. Il s’établit à 1,26 % avant frais et à −1,74 % après frais. Avec les cours seuls, le portefeuille d’Extra Trees rapporte 0,34 % par année après frais.

#figure(image("../results/figures/richesse_nette_usa.png", width: 100%), numbering: none, caption: [Évolution de 100 dollars américains du 2 janvier 2008 au 1er mai 2024. Extra Trees termine à 75,06 dollars et le portefeuille équipondéré à 522,77 dollars.])

Aux États-Unis, *Elastic Net* attribue chaque mois la même prévision aux 50 actions. Le portefeuille conserve donc ses 100 \$ US en liquidités pendant les 196 mois, au taux d’intérêt supposé nul. Au Canada, la version d’Elastic Net estimée avec les données économiques permet de départager les actions durant 24 mois sur 196.

Le portefeuille équipondéré américain rapporte 10,66 % par année après frais. Pour une mise initiale de 100 \$ US, sa valeur atteint 522,77 \$ US au 1er mai 2024, comparativement à 75,06 \$ US pour le portefeuille d’Extra Trees constitué avec les données économiques.

#pagebreak()
== Les résultats se maintiennent-ils d’une période à l’autre ?

Nous avons rapporté le rendement mensuel net moyen de chaque stratégie à l’écart type de ses rendements mensuels. Ce rapport correspond au *ratio de Sharpe* lorsque le taux sans risque est nul. Pour obtenir le ratio annualisé, nous le multiplions par la racine carrée de douze.

Le ratio de Sharpe déflaté, proposé par #link("https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf")[Bailey et López de Prado (2014)], tient compte du nombre de stratégies comparées et de la dispersion de leurs résultats. Nous avons retenu les sept stratégies dont le rendement varie dans chacune des périodes comparées. Pour Elastic Net, la volatilité nulle durant certaines périodes empêche de calculer ce ratio.

#figure(image("../results/figures/dsr_par_modele.png", width: 100%), numbering: none, caption: [Rapport entre le rendement et le risque des sept stratégies comparables. Le ratio de la forêt aléatoire au Canada est de 0,15, sous le seuil estimé de 0,218.])

Au Canada, le meilleur ratio annualisé est celui de la forêt aléatoire (0,148). Il est inférieur au seuil estimé pour sept stratégies (0,218). Aux États-Unis, les sept ratios sont négatifs.

Nous avons également partagé la période d’évaluation en huit blocs successifs. Pour chacune des 70 façons d’en retenir quatre, nous avons choisi la stratégie ayant le meilleur ratio sur ces quatre blocs. Nous avons ensuite vérifié son classement sur les quatre autres.

Au #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/partitions_canada.csv")[Canada], Hist Gradient Boosting arrive en tête dans 23 des 70 répartitions. Dans 18 de ces 23 cas, il se situe sous la médiane sur les quatre autres blocs. Aux #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/partitions_usa.csv")[États-Unis], Extra Trees arrive en tête dans 35 répartitions et se situe ensuite sous la médiane dans 8 de ces 35 cas.

Tous modèles confondus, la stratégie retenue se retrouve sous la médiane dans 59 cas sur 70 au Canada et 38 sur 70 aux États-Unis. Comme les mêmes mois se retrouvent dans plusieurs répartitions, ces fréquences décrivent la stabilité du classement sur notre échantillon.

#pagebreak()
== Résultats complémentaires par sous-période

Dans un exercice distinct, nous avons réestimé les modèles en excluant deux périodes à la fois, puis treize mois de part et d’autre. Certaines observations d’entraînement sont alors postérieures à la période étudiée. Ces résultats servent uniquement à apprécier la sensibilité au choix des périodes.

#figure(image("../results/figures/cpcv_canada.png", width: 100%), numbering: none, caption: [Canada. Ratio de Sharpe moyen de chaque modèle pour les huit blocs, selon les 28 paires de blocs retenues pour la validation.])

#figure(image("../results/figures/cpcv_usa.png", width: 100%), numbering: none, caption: [États-Unis. Ratios par bloc de validation. Une case sans valeur correspond à une volatilité nulle sur tous les essais disponibles pour le bloc.])

#pagebreak()
== Que peut-on conclure des quatorze comparaisons de précision ?

Chacun des sept modèles donne lieu à une comparaison dans chaque pays. Comme le soulignent #link("https://www.nber.org/papers/w20592")[Harvey, Liu et Zhu], plus on examine de relations, plus on risque d’attribuer au pouvoir prédictif d’une variable un résultat obtenu par hasard.

Pour chaque mois, nous calculons la réduction moyenne des écarts de prévision au carré lorsqu’on ajoute les indicateurs économiques. Nous divisons ensuite le gain moyen des 196 mois par son erreur type, qui mesure l’incertitude entourant cette moyenne.

#figure(image("../results/figures/precision_comparee.png", width: 100%), numbering: none, caption: [Gain de précision rapporté à son erreur type pour chacun des sept modèles au Canada et aux États-Unis.])

Au Canada, le gain moyen d’Extra Trees représente 2,60 fois son erreur type. Pour chacune des 14 comparaisons, nous avons calculé une valeur p bilatérale. Elle mesure la probabilité d’obtenir une statistique au moins aussi extrême si le gain moyen est nul. Extra Trees au Canada obtient la plus petite valeur p, soit 0,0094. Après #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/comparaisons.csv")[ajustement pour les 14 comparaisons par la méthode de Holm], elle atteint 0,132. Aucun gain ne franchit alors le seuil de 5 %.

== La précision et le choix des titres

Au Canada, l’ajout des indicateurs économiques fait passer le R² d’*Hist Gradient Boosting* de 0,15 % à −1,00 %. Pourtant, le rendement annuel composé de son portefeuille après frais passe de −6,89 % à 0,69 %.

Aux États-Unis, on observe l’inverse pour *Ridge non linéaire*. Le R² passe de 1,08 % à 1,25 %, tandis que le rendement annuel composé après frais passe de −2,84 % à −4,85 %.

Les 50 rendements mensuels entrent dans le calcul du R². En revanche, pour un portefeuille de dix achats et de dix ventes, intervertir les titres classés au 25ᵉ et au 26ᵉ rang ne change aucune position. Intervertir les titres classés au 10ᵉ et au 11ᵉ rang modifie la composition du portefeuille.

#pagebreak()
== Quelle information économique était disponible à la date de formation ?

Au début d’avril 2024, le gestionnaire canadien connaissait déjà l’inflation du mois de février. Pour le produit intérieur brut (PIB), la #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/vintages_ca_calendrier.csv")[dernière publication disponible] datait du 28 mars et portait sur janvier. Dans une base téléchargée en juin, il peut retrouver les chiffres des deux mois, y compris des révisions publiées depuis avril.

Les travaux de #link("https://www.sciencedirect.com/science/article/abs/pii/S0304407601000720")[Croushore et Stark (2001)] nous amènent à distinguer la période que décrit un indicateur de la date à laquelle sa valeur est connue. Nous appelons *millésime* l’édition de la base publiée à une date donnée.

Pour le Canada, nous avons retenu les #link("https://www.statcan.gc.ca/en/developers/real-time-data-tables")[publications successives de Statistique Canada] sur le PIB de l’ensemble de l’économie, des biens et des services, ainsi que trois mesures de l’inflation fondamentale. L’apprentissage commence en janvier 2017. Nous évaluons les prévisions de janvier 2020 à avril 2024, soit 52 mois pour les 50 titres canadiens.

Nous avons d’abord estimé Extra Trees à partir des cours seuls. Nous y avons ajouté les indicateurs publiés avant chaque décision. Puis, en conservant les mêmes mois d’observation, nous avons remplacé leurs valeurs par celles de juin 2024. Enfin, nous avons appliqué un délai uniforme de deux mois aux valeurs révisées.

#figure(image("../results/figures/millesimes_canada.png", width: 100%), numbering: none, caption: [Canada. Dispersion des R² et des rendements après frais sur vingt tirages des arbres pour les quatre versions d’Extra Trees.])

Les seuils utilisés par Extra Trees pour construire ses arbres sont en partie aléatoires. Pour déterminer dans quelle mesure les résultats dépendent de ces tirages, nous avons répété chaque estimation vingt fois. Le rendement annuel composé médian après frais s’établit à 8,86 % avec les cours seuls, à 13,64 % avec les publications historiques et à 16,12 % avec les valeurs révisées des mêmes mois.

Sur les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/vintages_ca.csv")[vingt tirages], l’ajout des données publiées améliore le rendement après frais dix-sept fois et le R² une seule fois. La corrélation de rang médiane passe de 0,021 à 0,047. Le classement des titres s’améliore donc légèrement, même si les rendements prévus s’éloignent généralement des rendements réalisés.

Ces vingt estimations portent sur les mêmes 52 mois de Bourse. Si l’on calcule d’abord l’avantage moyen sur les vingt tirages pour chaque mois, on obtient un gain de 0,36 point de pourcentage par mois. Son #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/vintages_ca_intervalles.csv")[intervalle à 95 %] va de −0,86 à +1,58 point. Sur ces 52 mois, les données restent compatibles avec un avantage comme avec un désavantage des indicateurs économiques.

#pagebreak()
== Les révisions ont-elles le même effet aux États-Unis ?

Pour les États-Unis, nous disposons de 18 indicateurs comparables dans les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/vintages_us.md")[éditions successives de FRED-MD]. L’étude principale en utilise 126. Le mois indiqué sur un fichier peut précéder celui de sa diffusion. Par exemple, la Fed de Saint-Louis a annoncé la #link("https://fred.stlouisfed.org/news/2016/08/fred-md-has-been-updated-11")[publication du millésime de juillet 2016 le 4 août].

Nous utilisons le fichier daté de deux mois avant la formation du portefeuille. La dernière observation qu’il contient remonte alors à trois mois au minimum. Pour 84 des 3 528 observations économiques de la période d’évaluation, il faut remonter encore plus loin. Les éditions antérieures à 2015 sont des reconstitutions. Le calendrier demeure donc une approximation.

#table(
  columns: (1fr, 28mm, 37mm),
  stroke: (x, y) => if y == 0 { (bottom: 0.6pt) } else { none },
  align: (left, right, right),
  fill: (x, y) => if y == 0 { rgb("#e3eef4") } else if calc.even(y) { rgb("#f4f8fa") },
  inset: 5pt,
    [*Extra Trees aux États-Unis, de janvier 2008 à avril 2024*],
    [*R² hors échantillon*],
    [*Rendement annuel net composé*],
    [Cours seuls],
    [1,12 %],
    [0,34 %],
    [Millésimes historiques],
    [−1,14 %],
    [−4,87 %],
    [Valeurs de juin 2024 pour les mêmes mois],
    [−2,04 %],
    [−4,75 %],
    [Valeurs de juin 2024 avec un délai de deux mois],
    [−2,60 %],
    [−5,37 %],
)

Le tableau présente les résultats du premier tirage. Entre la deuxième et la troisième ligne, les révisions accroissent le rendement annuel du portefeuille de 0,12 point de pourcentage. Dans le #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/vintages_us.csv")[deuxième tirage], elles le réduisent de 1,76 point. Dans les deux cas, les prévisions d’Extra Trees sont les plus précises avec les cours seuls.

Dans quelle mesure ces deux portefeuilles détiennent-ils les mêmes titres ? Nous avons repris les dix achats et les dix ventes à découvert de chaque mois en conservant les mêmes dates d’observation et le même tirage des arbres.

#figure(image("../results/figures/positions_revisions.png", width: 100%), numbering: none, caption: [Nombre moyen de positions communes aux portefeuilles américains d’Extra Trees construits à partir des valeurs historiques ou révisées des mêmes indicateurs.])

Sur les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/vintages_us_positions.csv")[196 mois et les deux tirages], les deux portefeuilles ont en moyenne *5,46 achats sur dix et 4,81 ventes à découvert sur dix en commun*. Même lorsque les rendements annuels sont proches, près de la moitié des positions diffèrent.

#pagebreak()
== Quelles entreprises figurent dans les portefeuilles au début de la période ?

En décembre 2007, le fonds iShares MSCI Canada (EWC) détenait des actions de Nortel. Le fonds iShares Core S&P 500 (IVV) détenait des actions de Lehman Brothers. En retenant uniquement des sociétés encore cotées à la fin de la période, nous écartons d’emblée certains titres que le gestionnaire aurait pu acheter. C’est ce qu’on appelle le *biais de survie*.

#figure(image("../results/figures/composition_fonds.png", width: 100%), numbering: none, caption: [Poids des actions détenues à chaque fin d’année dont les symboles ne figurent plus dans les deux fonds en avril 2024.])

Parmi les 108 lignes d’actions du fonds canadien en décembre 2007, 61 symboles ne figurent plus dans le relevé d’avril 2024. Ils représentaient *40,29 % de la valeur des actions du fonds*. Aux États-Unis, les 271 symboles absents sur 500 représentaient 37,25 % de cette valeur.

Une fusion, un changement de symbole ou une sortie du fonds peuvent également expliquer une absence. Les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/survie_fonds.csv")[36 relevés de positions] permettent de mesurer ce renouvellement. Pour estimer le biais de rendement des 50 titres de chaque pays, il faudrait suivre les sociétés à l’aide d’identifiants permanents et disposer des #link("https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1997.tb03818.x")[rendements de radiation].

Nous avons donc repris l’exercice sur #link("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_49_ind_port.html")[49 portefeuilles sectoriels américains] dont Kenneth French renouvelle la composition chaque année. Cette fois, le gestionnaire classe les secteurs. Chaque entreprise y occupe une place proportionnelle à sa valeur boursière.

De janvier 2008 à avril 2024, le portefeuille d’Extra Trees constitué avec les cours seuls perd 3,83 % par année après frais. Avec les indicateurs historiques, il perd 3,91 %. La #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/survie.md")[comparaison sectorielle] porte également sur une pondération égale des entreprises et tient compte du délai de diffusion des données dans une estimation distincte.

#pagebreak()
== Que donnent les prévisions après avril 2024 ?

#link("https://afajof.org/issue/volume-71-issue-1/")[McLean et Pontiff (2016)] étudient ce qu’il advient de la prévisibilité des rendements au-delà de la période initialement étudiée. Nous avons retenu deux cycles annuels complets de composition des portefeuilles sectoriels, de juillet 2024 à juin 2026. Les rendements correspondants étaient déjà publics au moment de l’étude.

Nous avons #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/PROTOCOLE_HORS_PERIODE.md")[fixé les règles avant le calcul]. Les deux versions d’Extra Trees restent estimées sur les observations allant jusqu’en avril 2024. Pour tenir compte du délai de diffusion des portefeuilles de recherche, les caractéristiques boursières s’arrêtent quatre mois avant le mois de formation.

#figure(image("../results/figures/hors_periode.png", width: 100%), numbering: none, caption: [Prévisions des 49 secteurs américains. Gain mensuel de précision et rendement cumulé des deux portefeuilles après frais de juillet 2024 à juin 2026.])

Les données économiques réduisent la moyenne des écarts au carré *12 mois sur 24*. Sur l’ensemble des 1 176 rendements sectoriels, le R² s’établit à 4,22 % pour les cours seuls et à 2,78 % avec les indicateurs. L’#link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/hors_periode_intervalle.csv")[intervalle à 95 % du gain moyen de précision] comprend zéro.

Le rendement annuel composé après frais s’établit à 7,25 % avec les cours seuls et à −0,64 % avec les indicateurs. Si l’on applique aussi le délai de quatre mois aux rendements servant à l’apprentissage, la dernière position admissible remonte à février 2024. Les rendements passent alors à #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/hors_periode_sensibilite.csv")[3,42 % et 2,84 %]. L’écart de rendement dépend donc beaucoup des derniers mois utilisés pour estimer le modèle.

#pagebreak()
== Comment évaluer les prévisions sur une période encore inconnue ?

Nous avons réservé les 36 mois de janvier 2027 à décembre 2029 à une évaluation prospective. Les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/prospectif/2027-01.json")[deux prévisions de chacun des 49 secteurs pour janvier 2027] ont été enregistrées en décembre 2026, avant de connaître les rendements du mois.

Le critère principal est la réduction moyenne des écarts de prévision au carré. Nous comparerons les deux versions d’Extra Trees sur les mêmes secteurs et les mêmes mois. La dernière position prendra fin à la première clôture de janvier 2030. Le #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/PROTOCOLE_HORS_PERIODE.md")[protocole] exige un enregistrement préalable pour chacun des 36 mois.

== Temps de calcul et vérification des résultats

L’estimation des arbres de la forêt aléatoire représente une part importante du temps de calcul. Nous avons réparti cette tâche entre plusieurs processeurs et réutilisé les composantes principales lorsque les modèles portent sur les mêmes observations d’apprentissage.

#figure(image("../results/figures/bench_calcul.png", width: 100%), numbering: none, caption: [Temps médians avant et après optimisation pour les sept modèles, la forêt aléatoire et les 32 simulations de portefeuille.])

Pour les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/performances.md")[six répétitions canadiennes de 2015], la durée médiane d’estimation et de prévision des sept modèles passe de 4,00 à 1,09 seconde. L’estimation des arbres utilise quinze fils d’exécution au lieu de deux.

Nous avons également écrit en #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/native/frais.cpp")[C++] le calcul des frais pour les 32 portefeuilles et les 41 tarifs. Sur dix répétitions, ce calcul prend #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/bench_frais.csv")[2,69 millisecondes en médiane], comparativement à 38,13 millisecondes avec NumPy, hors compilation. La réestimation complète des deux pays conserve les mêmes classements et les 7 056 rendements mensuels nets de l’étude principale.

#pagebreak()
== Reproduire les résultats

Les #link("https://github.com/Guilou001/05-memoire-2.0/tree/main/results/")[données de validation, prévisions et rendements mensuels] permettent de vérifier les chiffres et de produire les quatorze graphiques sans télécharger les cours. Avec Python 3.12 et #link("https://docs.astral.sh/uv/")[uv], on peut procéder de la façon suivante.

#raw("uv sync --locked --all-extras\nuv run pytest\nuv run python scripts/placebo.py\nuv run python scripts/comparaisons.py\nuv run python scripts/frais.py\nuv run m2 figures --country both\nuv run python scripts/figures_etude.py\nuv run python scripts/bench_figure.py", block: true, lang: "bash")

Le #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/ETUDE_DETAILLEE.md")[protocole détaillé] et la #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/docs/EXPERIENCES.md")[note sur les expériences complémentaires] précisent comment obtenir les données brutes et réestimer les modèles. Les tableaux présentent séparément les #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/walk_forward_canada.csv")[résultats canadiens] et #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/results/tables/walk_forward_usa.csv")[américains].

== English summary

We estimated seven monthly stock return models on 50 stocks in each country, first using price histories alone and then adding domestic economic indicators. Over 196 months, forecast accuracy improved for Extra Trees, random forests, Elastic Net and nonlinear Ridge in Canada. Only nonlinear Ridge improved in the United States.

For Canadian Extra Trees, replacing all 50 stock forecasts with their monthly average reduced the out-of-sample R² from 1.411% to 1.406%. The average monthly rank correlation between predicted and realized returns was 0.0007. The portfolio based on these forecasts lost 1.36% per year after transaction costs.

We also compared historical releases with revised Canadian and US economic data and examined 49 annually reconstituted US industry portfolios. From July 2024 to June 2026, adding economic indicators improved forecast accuracy in 12 of 24 months. These returns were already public. The separate prospective test covers 2027–2029. We recorded January 2027 forecasts in December 2026.

Guillaume Vaudescal, _Mémoire 2.0_, prolongement du mémoire de maîtrise en économique déposé à l’UQAM en décembre 2024. Thomas Vaudescal a conçu l’infrastructure du programme initial de 2024. #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/LICENSE")[Licence du code] · #link("https://github.com/Guilou001/05-memoire-2.0/blob/main/CITATION.cff")[Citer le projet].
