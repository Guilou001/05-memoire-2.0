"""Figures des expériences complémentaires, à partir des seuls résultats numériques publiés."""

import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator

from memoire2.report import INK, MUTED, NOMS_FR, PETROL, RULE, RUST, STEEL, _figure, _num, _save
from memoire2.runner import RESULTS

TABLES = RESULTS / "tables"
GRIS = "#8A9DAA"
MONTHS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")


def axis(fig, rect, title, *, percent=True, vertical=False):
    ax = fig.add_axes(rect)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=9, colors=MUTED, labelsize=12)
    ax.set_title(title, loc="left", weight="bold", color=INK, pad=18, fontsize=15)
    ax.grid(axis="x" if vertical else "y", color=RULE, lw=0.9)
    scale = ax.xaxis if vertical else ax.yaxis
    scale.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    if percent:
        scale.set_major_formatter(
            FuncFormatter(lambda x, _: _num(x, 1 if abs(x) < 2 and not float(x).is_integer() else 0) + " %")
        )
    return ax


def canada():
    d = pd.read_csv(TABLES / "vintages_ca.csv")
    n = d.seed.nunique()
    order = ["prix", "historique", "revise_dates", "revise"]
    labels = [
        "Cours seuls",
        "Données publiées",
        "Données révisées\nmêmes mois",
        "Données révisées\ndélai fixe de deux mois",
    ]
    fig = _figure(
        f"Canada   ·   {n} estimations d’Extra Trees sur les mêmes {int(d.mois.iloc[0])} mois",
        "Chaque point correspond à un tirage des arbres. Le trait vertical et le nombre à droite indiquent la médiane.",
        6.65,
    )
    for i, (metric, name) in enumerate(
        [("r2", "R² hors échantillon"), ("cagr_net", "Rendement annuel composé après frais")]
    ):
        values = d.pivot(index="seed", columns="variante", values=metric)[order] * 100
        ax = axis(fig, [0.194 + i * 0.411, 0.185, 0.305, 0.536], name, vertical=True)
        ax.set_yticks(range(4), labels if not i else [""] * 4, fontsize=12.2, color=INK)
        ax.set_ylim(3.5, -0.5)
        ax.set_xlim(*([-0.02, 1.26] if i == 0 else [-3, 24]))
        for j, key in enumerate(order):
            x = values[key].sort_values()
            y = j + np.tile([0, -0.085, 0.085, -0.17, 0.17], int(np.ceil(n / 5)))[:n]
            c = [STEEL, PETROL, RUST, GRIS][j]
            ax.scatter(x, y, facecolor=c, s=38, alpha=0.74, edgecolor="white", linewidth=0.7)
            ax.vlines(x.median(), j - 0.278, j + 0.278, lw=3, color=c)
            ax.text(
                1.018,
                j,
                _num(x.median()) + " %",
                transform=ax.get_yaxis_transform(),
                va="center",
                weight="bold",
                fontsize=12.3,
                color=c,
            )
        if i:
            ax.axvline(0, color=GRIS, lw=1)
    return _save(
        fig,
        RESULTS,
        "millesimes_canada",
        "Janvier 2020 à avril 2024. Six indicateurs de Statistique Canada. Les versions révisées utilisent les éditions de juin 2024.\nLes vingt tirages portent sur les mêmes titres et les mêmes dates. Leur dispersion mesure la sensibilité au choix des arbres.",
    )


def funds():
    data = pd.read_csv(TABLES / "survie_fonds.csv", parse_dates=["date", "reference"])
    date = data.reference.unique()[0]
    ref = pd.Timestamp(date)
    data = data[data.date < ref]
    fig = _figure(
        f"Composition des fonds   ·   Titres absents du relevé du {ref:%d/%m/%Y}",
        "Part de la valeur des actions de chaque fin d’année dont le symbole ne figure plus dans le relevé de référence.",
        5.8,
    )
    for i, (fund, name, c) in enumerate(
        [("EWC", "EWC   ·   Actions canadiennes", PETROL), ("IVV", "IVV   ·   Actions américaines", STEEL)]
    ):
        d = data[data.fonds == fund].sort_values("date")
        ax = axis(fig, [0.073 + i * 0.48, 0.205, 0.395, 0.48], name)
        x = d.date.dt.year.to_numpy()
        y = d.poids_absents.to_numpy() * 100
        ax.bar(x, y, width=0.68, color=c)
        ax.set_xticks(x[::4])
        ax.set_ylim(0, 1.27 * data.poids_absents.max() * 100)
        ax.text(x[0], y[0] + 2, _num(y[0]) + " %", color=c, fontsize=13, fontweight="bold")
    return _save(
        fig,
        RESULTS,
        "composition_fonds",
        "Source : relevés de positions d’iShares. Les absences incluent des changements de symbole, des fusions et des sorties du fonds.\nLa valeur des lignes ambiguës est exclue du numérateur. Ces proportions ne mesurent pas les pertes subies par les porteurs de parts.",
    )


def fees():
    d = pd.read_csv(TABLES / "frais.csv")
    d = d[(d.pays == "canada") & (d.variables == "macro")]
    fig = _figure(
        f"Canada   ·   Rendement annuel selon {d.frais.nunique()} hypothèses de frais",
        "Les classements restent fixes. Après chaque opération, nous recalculons la valeur du portefeuille et les montants à négocier.",
        6.1,
    )
    ax = axis(fig, [0.085, 0.225, 0.625, 0.47], "Rendement annuel composé après frais")
    for name, label, c, ls in [
        ("random_forest", "Forêt aléatoire", PETROL, "-"),
        ("hist_gb", "Hist Gradient Boosting", STEEL, "--"),
        ("extra_trees", "Extra Trees", RUST, "-"),
    ]:
        ds = d[d.modele == name].sort_values("frais")
        x = ds.frais * 10000
        y = ds.cagr * 100
        ax.plot(x, y, lw=2.7, color=c, linestyle=ls, label=label)
        ax.scatter([10], [y[np.isclose(x, 10)].item()], s=70, color=c, edgecolor="white", zorder=4)
    ax.axhline(0, color=GRIS, lw=1.1)
    ax.axvline(10, color=GRIS, lw=1.2, ls=":")
    ax.set_xticks(range(0, 21, 5))
    ax.set_xlim(0, 20)
    ax.set_xlabel("Coût par montant négocié, en points de base", fontsize=12.5, color=INK, labelpad=7)
    ax.legend(loc="center left", bbox_to_anchor=(1.03, 0.5), frameon=False, fontsize=13, labelcolor=INK)
    return _save(
        fig,
        RESULTS,
        "couts_canada",
        "Janvier 2008 à avril 2024. Modèles avec les indicateurs économiques. Les points indiquent les frais de 0,10 % retenus dans l’étude.",
    )


def followup():
    data = pd.read_csv(TABLES / "hors_periode_mensuel.csv", index_col=0, parse_dates=True)
    dates = data.index
    x = np.arange(len(dates))
    gain = data.gain_mse * 10000
    fig = _figure(
        f"États-Unis   ·   Les indicateurs améliorent la précision {int((gain > 0).sum())} mois sur {len(gain)}",
        "Chaque mois, nous comparons les prévisions d’Extra Trees pour les 49 portefeuilles sectoriels américains.",
        7.4,
    )
    ax = axis(
        fig, [0.085, 0.556, 0.88, 0.216], "Gain de précision mensuel, en points de pourcentage au carré", percent=False
    )
    ax.bar(x, gain, color=np.where(gain > 0, PETROL, RUST), width=0.72)
    ax.axhline(0, color=GRIS, lw=1)
    ax.set_xlim(-0.65, len(x) - 0.35)
    ax.set_xticks([])
    ax = axis(fig, [0.085, 0.188, 0.88, 0.215], "Rendement cumulé après frais depuis le 1er juillet 2024")
    for col, c, label in [("prix", STEEL, "Cours seuls"), ("historique", PETROL, "Cours et indicateurs publiés")]:
        y = ((1 + data["net_" + col]).cumprod() - 1) * 100
        ax.plot(x, y, lw=2.6, color=c, marker="o", ms=4, label=label)
    ax.axhline(0, color=GRIS, lw=1)
    ax.set_xlim(-0.65, len(x) - 0.35)
    ax.set_xticks(x[::3], [f"{MONTHS[d.month - 1]} {d.year}" for d in dates[::3]])
    ax.legend(loc="lower right", bbox_to_anchor=(1.02, 1.02), ncols=2, frameon=False, fontsize=11.5, labelcolor=INK)
    return _save(
        fig,
        RESULTS,
        "hors_periode",
        "En haut, une barre verte indique que les données économiques réduisent la moyenne des écarts au carré. En bas, chaque date désigne\nle mois de constitution du portefeuille. La dernière position se termine le 1er juillet 2026.",
    )


def gains():
    data = pd.read_csv(TABLES / "comparaisons.csv")
    d = data.pivot(index="modele", columns="pays", values="statistique").sort_values("canada", ascending=False)
    fig = _figure(
        f"Précision des prévisions   ·   {len(data)} comparaisons sur {int(data.mois.iloc[0])} mois",
        "À droite de zéro, la prévision la plus précise est celle qui inclut les indicateurs économiques. À gauche, c’est celle fondée sur les cours seuls.",
        6.3,
    )
    ax = axis(
        fig,
        [0.225, 0.178, 0.733, 0.537],
        "Gain moyen de précision divisé par son erreur type",
        percent=False,
        vertical=True,
    )
    y = np.arange(len(d))
    ax.set_yticks(y, [NOMS_FR[k] for k in d.index], color=INK, fontsize=12.6)
    ax.set_ylim(len(y) - 0.45, -0.55)
    ax.set_xlim(-2.36, 3.05)
    ax.set_xticks(np.arange(-2, 4))
    ax.axvline(0, color=MUTED, lw=1.3)
    ax.hlines(y, d.min(axis=1), d.max(axis=1), lw=2.2, color="#C7D4DC")
    for key, label, marker, col in [("canada", "Canada", "o", PETROL), ("usa", "États-Unis", "D", RUST)]:
        ax.scatter(d[key], y, label=label, marker=marker, s=88, color=col, edgecolor="white", zorder=3)
    ax.legend(loc="lower right", bbox_to_anchor=(1.02, 1.03), frameon=False, ncols=2, labelcolor=INK, fontsize=12)
    return _save(
        fig,
        RESULTS,
        "precision_comparee",
        "Janvier 2008 à avril 2024. Le gain correspond à la réduction de la moyenne des écarts au carré pour les 50 actions de chaque pays.\nNous calculons l’erreur type de Newey et West en tenant compte des six mois précédents.",
    )


def positions():
    data = pd.read_csv(TABLES / "vintages_us_positions.csv", parse_dates=["date"])
    counts = data.groupby("date")[["achats", "ventes"]].mean()
    smooth = counts.rolling(12).mean().dropna()
    fig = _figure(
        f"États-Unis   ·   Choix des titres avant et après révision sur {len(counts)} mois",
        "Nous remplaçons les valeurs historiques des 18 indicateurs par leurs valeurs de juin 2024, en conservant les mêmes mois d’observation.",
        6.0,
    )
    ax = axis(
        fig,
        [0.077, 0.197, 0.88, 0.51],
        "Nombre de positions communes sur dix, moyenne mobile sur douze mois",
        percent=False,
    )
    for key, label, col, style in [("achats", "Achats", PETROL, "-"), ("ventes", "Ventes à découvert", RUST, "--")]:
        ax.plot(smooth.index, smooth[key], color=col, lw=2.5, linestyle=style, label=label)
    ax.set_ylim(0, 10)
    ax.set_yticks(range(0, 11, 2))
    ax.set_xlim(smooth.index[0], smooth.index[-1])
    dates = pd.date_range(smooth.index[0], smooth.index[-1], freq="2YS")
    ax.set_xticks(dates, [str(d.year) for d in dates])
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.002), frameon=False, ncols=2, labelcolor=INK, fontsize=12.5)
    return _save(
        fig,
        RESULTS,
        "positions_revisions",
        "Janvier 2008 à avril 2024. Un titre acheté dans les deux portefeuilles compte pour un achat commun. Nous procédons de même pour les ventes\nà découvert. Chaque mois, nous faisons la moyenne des deux tirages avant de calculer la moyenne mobile.",
    )


if __name__ == "__main__":
    for plot in (canada, funds, fees, followup, gains, positions):
        print(plot())
