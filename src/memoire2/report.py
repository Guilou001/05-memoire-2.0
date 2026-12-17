"""Graphiques du mémoire à partir des seuls tableaux publiés dans results/tables."""

from __future__ import annotations

from math import comb
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, MaxNLocator, NullFormatter

from memoire2.runner import FEE, RESULTS
from memoire2.validation import contiguous_groups

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

PAYS = {"canada": "Canada", "usa": "États-Unis"}
DEVISES = {"canada": "CAD", "usa": "USD"}
NOMS_FR = {
    "ridge": "Ridge",
    "elastic_net": "Elastic Net",
    "random_forest": "Forêt aléatoire",
    "extra_trees": "Extra Trees",
    "hist_gb": "Hist Gradient Boosting",
    "mlp": "Perceptron multicouche",
    "rff_ridge": "Ridge non linéaire",
    "ensemble": "Combinaison",
    "controle_momentum_vol": "Momentum / volatilité",
    "equipondere_long_only": "Équipondéré",
}
INK, MUTED, RULE = "#122F40", "#456072", "#DFE7EC"
PETROL, RUST, STEEL = "#006A73", "#B04922", "#435D91"


def _num(x, digits=2, signed=False):
    pattern = f"{'+' if signed else ''}.{digits}f"
    return format(x, pattern).replace(".", ",").replace("-", "−")


def _figure(title, sub, height=6.9):
    fig = plt.figure(figsize=(13.8, height), facecolor="white")
    fig.text(0.02, 1 - 0.38 / height, title, fontsize=20, weight="bold", color=INK)
    fig.text(0.02, 1 - 0.78 / height, sub, fontsize=13, color=MUTED)
    return fig


def _save(fig, results_dir, filename, note):
    path = results_dir / "figures" / f"{filename}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.text(0.02, 0.025, note, fontsize=11.5, color=MUTED, va="bottom")
    fig.savefig(path, dpi=160)
    fig.savefig(path.with_suffix(".pdf"), metadata={"CreationDate": None})
    plt.close(fig)
    return path


def _table(results_dir, name, country):
    return pd.read_csv(results_dir / "tables" / f"{name}_{country}.csv", index_col=0)


def _calendar(results_dir, country):
    cal = _table(results_dir, "calendrier", country)
    cal.index = pd.to_datetime(cal.index)
    cal = cal.apply(pd.to_datetime)
    if not cal.index.equals(pd.date_range(cal.index.min(), cal.index.max(), freq="MS")):
        raise ValueError("Le calendrier doit comporter une ligne par mois.")
    if not (cal.achat < cal.fin).all() or not np.array_equal(cal.fin.iloc[:-1].values, cal.achat.iloc[1:].values):
        raise ValueError("Les périodes de détention doivent être consécutives.")
    return cal


def _period(results_dir):
    calendars = [_calendar(results_dir, country) for country in PAYS]
    if not calendars[0].index.equals(calendars[1].index):
        raise ValueError("Les deux pays doivent couvrir les mêmes mois.")
    cal = calendars[0]
    months = (
        "janvier",
        "février",
        "mars",
        "avril",
        "mai",
        "juin",
        "juillet",
        "août",
        "septembre",
        "octobre",
        "novembre",
        "décembre",
    )
    start, end = cal.achat.iloc[0], cal.fin.iloc[-1]
    return f"{months[start.month - 1]} {start.year} à {months[end.month - 1]} {end.year}"


def _panels(fig, models, bounds, columns, *, width=0.221, percent=False):
    """Deux axes à la même échelle, suivis de colonnes de chiffres alignées sur les modèles."""
    axes = {}
    for i, (country, name) in enumerate(PAYS.items()):
        left = 0.195 + 0.405 * i
        bottom = 1.02 / fig.get_figheight()
        ax = fig.add_axes([left, bottom, width, 1 - bottom - 1.70 / fig.get_figheight()])
        axes[country] = ax
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.set_xlim(bounds)
        ax.set_ylim(len(models) - 0.48, -0.52)
        ax.set_yticks(range(len(models)), [NOMS_FR[k] for k in models])
        ax.tick_params(axis="y", length=0, pad=12, colors=INK, labelsize=12.5, labelleft=i == 0)
        ax.tick_params(axis="x", length=0, pad=7, colors=MUTED, labelsize=11.5)
        ax.xaxis.set_major_locator(MaxNLocator(5, steps=[1, 2, 2.5, 5, 10]))
        ax.xaxis.set_major_formatter(
            lambda x, _: f"{x:g}".replace("-", "−").replace(".", ",") + (" %" if percent else "")
        )
        ax.grid(axis="x", color=RULE, linewidth=0.8)
        ax.axvline(0, lw=1.2, color="#8DA2B0")
        ax.set_title(name, color=INK, weight="bold", fontsize=15, loc="left", pad=13)
        for label, right, color in columns:
            ax.text(right, 1.04, label, transform=ax.transAxes, ha="right", fontsize=11.5, color=color, weight="bold")
        for j in range(len(models)):
            if j % 2:
                ax.axhspan(
                    j - 0.48,
                    j + 0.48,
                    xmin=-0.17 / width if not i else 0,
                    xmax=0.38 / width,
                    color="#F5F8FA",
                    ec="none",
                    clip_on=False,
                    zorder=-2,
                )
    return axes


def _cell(ax, i, column, text, bold=False):
    _, x, color = column
    ax.text(
        x,
        i,
        text,
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="center",
        fontsize=12,
        weight="bold" if bold else "normal",
        color=color,
    )


def _bounds(arrays):
    values = np.concatenate([np.ravel(a) for a in arrays])
    lo, hi = min(np.nanmin(values), 0), max(np.nanmax(values), 0)
    pad = (hi - lo) * 0.068 or 0.1
    return lo - pad, hi + pad


def presentation(results_dir: Path = RESULTS) -> Path:
    tables = {p: _table(results_dir, "walk_forward", p) for p in PAYS}
    models = list(NOMS_FR)
    rates = {p: 100 * data.loc[models, ["cagr_brut", "cagr_net"]] for p, data in tables.items()}
    fig = _figure(
        f"Rendements annuels composés de {_period(results_dir)}",
        "La barre du haut indique le rendement brut, celle du bas le rendement net. Les deux dernières lignes donnent les références.",
        height=7.55,
    )
    columns = [("Brut", 1.35, RUST), ("Net", 1.70, PETROL)]
    axes = _panels(fig, models, _bounds(rates.values()), columns, percent=True)
    for p, ax in axes.items():
        for j, key in enumerate(rates[p]):
            values = rates[p][key]
            ax.barh(np.arange(len(values)) + (j - 0.5) * 0.31, values, height=0.25, color=columns[j][2])
            for i, value in enumerate(values):
                _cell(ax, i, columns[j], _num(value) + " %", bold=j == 1)
        for i, name in enumerate(models):
            if tables[p].loc[name, "mois_actifs"] == 0:
                ax.text(
                    0.53,
                    i,
                    "Aucune position",
                    ha="left",
                    va="center",
                    color=MUTED,
                    transform=ax.get_yaxis_transform(),
                    fontsize=11.5,
                )
    return _save(
        fig,
        results_dir,
        "presentation",
        f"Les frais représentent {_num(100 * FEE)} % du montant échangé. Seul le portefeuille équipondéré détient toutes les actions.",
    )


def macro_comparison(results_dir: Path = RESULTS) -> Path:
    tables = {p: 100 * _table(results_dir, "comparaison_macro", p)[["r2_prix", "r2_macro"]].dropna() for p in PAYS}
    models = list(tables["canada"].index)
    changes = {p: t.loc[models, "r2_macro"] - t.loc[models, "r2_prix"] for p, t in tables.items()}
    gains = sum(int((d > 0).sum()) for d in changes.values())
    total = sum(len(d) for d in changes.values())
    fig = _figure(
        f"L’ajout des variables macroéconomiques améliore le R² dans {gains} cas sur {total}",
        "R² hors échantillon en %. Les barres représentent la variation du R² en points de pourcentage.",
        height=6.15,
    )
    columns = [("Prix seuls", 1.56, MUTED), ("Avec macro", 2.23, INK), ("Écart", 2.77, INK)]
    extent = np.concatenate(list(changes.values()))
    bounds = (min(-1.5, 1.5 * extent.min()), max(1.5, 1.5 * extent.max()))
    axes = _panels(fig, models, bounds, columns, width=0.137)
    for p, ax in axes.items():
        # Une observation extrême masquerait les variations inférieures à un point.
        ax.set_xscale("symlog", linthresh=1)
        ax.tick_params(axis="x", labelsize=10.5)
        lo, hi = ax.get_xlim()
        ax.xaxis.set_major_locator(FixedLocator([v for v in (-1000, -100, -10, -1, 0, 1, 10, 100) if lo < v < hi]))
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:g}".replace("-", "−"))
        for i, model in enumerate(models):
            diff = changes[p][model]
            color = PETROL if diff >= 0 else RUST
            ax.barh(i, diff, height=0.44, color=color)
            for column, value in zip(columns[:2], tables[p].loc[model], strict=True):
                _cell(ax, i, column, _num(value))
            _cell(ax, i, ("", columns[2][1], color), _num(diff, signed=True), bold=True)
    return _save(
        fig,
        results_dir,
        "comparaison_macro",
        "Échelle logarithmique au-delà d’un point de pourcentage en valeur absolue. Les écarts sont calculés avant arrondi.\n"
        "Un R² négatif indique une erreur quadratique plus élevée qu’en prévoyant un rendement nul.",
    )


def dsr_comparison(results_dir: Path = RESULTS) -> Path:
    tables = {p: _table(results_dir, "walk_forward", p).dropna(subset=["dsr"]) for p in PAYS}
    models = list(tables["canada"].index)
    if any(set(t.index) != set(models) or t.n_essais_dsr.unique().item() != len(models) for t in tables.values()):
        raise ValueError("Les candidats au ratio déflaté diffèrent entre les pays ou du nombre annoncé.")
    thresholds = {p: t.sharpe_seuil_dsr.dropna().unique().item() for p, t in tables.items()}
    fig = _figure(
        f"Ratios de Sharpe des {len(models)} stratégies retenues, de {_period(results_dir)}",
        "Les pointillés indiquent le meilleur ratio attendu par hasard. La dernière colonne donne le ratio de Sharpe déflaté.",
        height=6.5,
    )
    columns = [("Sharpe", 1.32, PETROL), ("Déflaté", 1.70, INK)]
    bounds = _bounds([t[["sharpe_net", "sharpe_seuil_dsr"]] for t in tables.values()])
    axes = _panels(fig, models, bounds, columns)
    for p, ax in axes.items():
        ax.axvline(thresholds[p], ls="--", lw=2, color=RUST)
        ax.text(1, 1.04, f"Seuil {_num(thresholds[p], 3)}", ha="right", color=RUST, fontsize=12, transform=ax.transAxes)
        for i, model in enumerate(models):
            row = tables[p].loc[model]
            ax.hlines(i, 0, row.sharpe_net, lw=3, color=PETROL)
            ax.plot(row.sharpe_net, i, "o", ms=7, color=PETROL)
            _cell(ax, i, columns[0], _num(row.sharpe_net), bold=True)
            _cell(ax, i, columns[1], "< 0,001" if row.dsr < 0.001 else _num(row.dsr, 3))
    omitted = [NOMS_FR[m] for m in list(NOMS_FR)[:-2] if m not in models]
    note = "Ratios non calculables sur certaines partitions pour " + ", ".join(omitted) + "." if omitted else ""
    return _save(
        fig,
        results_dir,
        "dsr_par_modele",
        "Les ratios sont annualisés après frais. Le ratio déflaté tient compte du nombre de stratégies comparées.\n"
        + note,
    )


def comparison_figures(results_dir: Path = RESULTS) -> list[Path]:
    return [presentation(results_dir), macro_comparison(results_dir), dsr_comparison(results_dir)]


def _wealth(results_dir, country, cal):
    """Capital à chaque clôture de sortie, avec les 100 dollars initiaux à la première entrée."""
    data = _table(results_dir, "mensuel", country)
    data.index = pd.to_datetime(data.index)
    main = data[data.variables.isin(["macro", "reference"])]
    returns = main.pivot(columns="model", values="net").loc[cal.index, list(NOMS_FR)]
    if returns.isna().any().any() or (returns <= -1).any().any():
        raise ValueError("Un rendement manque ou épuise le capital d’un portefeuille.")
    wealth = 100 * (1 + returns).cumprod()
    wealth.index = cal.fin
    wealth.loc[cal.achat.iloc[0]] = 100
    return wealth.sort_index()


def _wealth_figure(results_dir, country, cal):
    values = _wealth(results_dir, country, cal)
    start, end = values.index[[0, -1]]
    unit = DEVISES[country]
    fig = _figure(
        f"{PAYS[country]}   ·   Valeur de 100 {unit} investis le {start:%d/%m/%Y}",
        f"Évolution après frais jusqu’au {end:%d/%m/%Y}. Les montants à côté des noms indiquent la valeur finale en {unit}.",
        height=8.25,
    )
    groups = (
        ("ridge", "elastic_net", "rff_ridge"),
        ("random_forest", "extra_trees", "hist_gb"),
        ("mlp", "ensemble"),
        ("controle_momentum_vol", "equipondere_long_only"),
    )
    lower, upper = values.min().min() * 0.92, values.max().max() * 1.09
    ticks = [m * 10.0**e for e in range(-2, 6) for m in (1, 2, 5) if lower <= m * 10.0**e <= upper]
    for j, group in enumerate(groups):
        left, bottom = 0.094 + (j % 2) * 0.479, 0.507 - (j // 2) * 0.404
        ax = fig.add_axes([left, bottom, 0.40, 0.264])
        ax.spines[:].set_visible(False)
        ax.set_yscale("log")
        ax.set_ylim(lower, upper)
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(lambda x, _: f"{x:g}".replace(".", ","))
        ax.yaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(start, end)
        years = np.arange(start.year, end.year + 1, 4)
        ax.set_xticks([max(start, pd.Timestamp(year=int(year), month=1, day=1)) for year in years], years)
        ax.tick_params(which="both", colors=MUTED, labelsize=11, length=0, pad=5)
        ax.grid(axis="y", color=RULE)
        ax.axhline(100, lw=1.2, color="#9AACB8")
        for i, key in enumerate(group):
            ax.plot(
                values[key],
                color=(PETROL, RUST, STEEL)[i],
                lw=2,
                ls=("-", "--", "-.")[i],
                label=f"{NOMS_FR[key]}  ·  {_num(values[key].iloc[-1])}",
            )
        ax.legend(
            loc="lower left",
            bbox_to_anchor=(0, 1.02, 1, 0.2),
            ncol=2,
            mode="expand",
            frameon=False,
            labelcolor=INK,
            fontsize=11.3,
            handlelength=2,
            handletextpad=0.5,
            borderaxespad=0,
            borderpad=0,
        )
    fig.text(
        0.023,
        0.46,
        f"Valeur en {unit} de 100 {unit} au {start:%d/%m/%Y} (échelle logarithmique)",
        color=INK,
        fontsize=12.5,
        rotation=90,
        va="center",
    )
    return _save(
        fig,
        results_dir,
        f"richesse_nette_{country}",
        f"Les quatre graphiques suivent la même échelle. Les frais s’élèvent à {_num(100 * FEE)} % du montant échangé.",
    )


def _blocks_figure(results_dir, country, cal):
    matrix = _table(results_dir, "cpcv_sharpe", country)
    n = matrix.shape[1]
    groups = contiguous_groups(cal.index, n)
    dates = []
    for k in range(n):
        months = cal.index[groups == k]
        dates.append(f"{months[0]:%m/%Y}\n{months[-1]:%m/%Y}")
    fig = _figure(
        f"{PAYS[country]}   ·   Ratios de Sharpe nets sur {n} périodes de validation",
        f"Chaque colonne indique le premier et le dernier mois de formation. Les {comb(n, 2)} paires de périodes sont testées.",
        height=6.25,
    )
    ax = fig.add_axes([0.207, 0.18, 0.77, 0.53])
    ax.spines[:].set_visible(False)
    ax.tick_params(axis="both", length=0, labelsize=12, pad=10, colors=INK)
    ax.xaxis.tick_top()
    ax.set_xticks(range(n), dates)
    ax.set_yticks(range(len(matrix)), [NOMS_FR[i] for i in matrix.index])
    cmap = LinearSegmentedColormap.from_list("sharpe", [RUST, "#F7F8FA", PETROL])
    # Même saturation dans les deux pays. Les nombres restent visibles hors de l’intervalle.
    ax.imshow(matrix, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
    for i, j in np.ndindex(matrix.shape):
        x = matrix.iat[i, j]
        ax.text(
            j,
            i,
            _num(x) if pd.notna(x) else "n. d.",
            ha="center",
            va="center",
            fontsize=13,
            color="white" if abs(x) > 0.745 else "#0B2233",
        )
    ax.set_xticks(np.arange(0.5, n - 0.5, 1), minor=True)
    ax.set_yticks(np.arange(0.5, len(matrix) - 0.5, 1), minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", color="white", lw=2)
    return _save(
        fig,
        results_dir,
        f"cpcv_{country}",
        f"Chaque case donne la moyenne des ratios annualisés disponibles parmi les {n - 1} essais incluant la période (n. d. si aucun).\n"
        "Cette comparaison est descriptive. Les modèles peuvent avoir été estimés à partir de mois ultérieurs.",
    )


def figures_for_country(country: str, results_dir: Path = RESULTS) -> list[Path]:
    cal = _calendar(results_dir, country)
    return [_wealth_figure(results_dir, country, cal), _blocks_figure(results_dir, country, cal)]
