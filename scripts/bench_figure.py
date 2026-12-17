"""Dessine les temps mesurés à partir du seul tableau public des répétitions."""

from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

from memoire2.report import INK, MUTED, PETROL, RULE, RUST, _figure, _num, _save
from memoire2.runner import RESULTS


def figure(results_dir: Path = RESULTS) -> Path:
    data = pd.read_csv(results_dir / "tables" / "bench_calcul.csv")
    labels = {
        "sept_modeles": ("Sept modèles", "Canada, prévisions de 2015"),
        "foret": ("Forêt aléatoire seule", "Canada, prévisions de 2015"),
        "portefeuille": ("32 portefeuilles", "Deux pays, 196 mois"),
    }
    counts = data.groupby("calcul").size()
    times = data[["avant_s", "apres_s"]].to_numpy()
    if (
        set(counts.index) != set(labels)
        or counts.nunique() != 1
        or data.duplicated(["calcul", "repetition"]).any()
        or data.fils_arbres.nunique() != 1
        or not np.isfinite(times).all()
        or (times <= 0).any()
    ):
        raise ValueError("Les mesures doivent couvrir les mêmes calculs et le même nombre de répétitions.")
    medians = data.groupby("calcul")[["avant_s", "apres_s"]].median().loc[list(labels)]
    ratios = medians.avant_s / medians.apres_s
    gain = 100 * (1 - 1 / ratios.iloc[0])
    title = f"Sept modèles au Canada   ·   {_num(abs(gain), 1)} % de temps en {'moins' if gain >= 0 else 'plus'}"
    subtitle = f"Médiane de {counts.iloc[0]} mesures par calcul. Pour les forêts, le nombre de fils d’exécution passe de 2 à {int(data.fils_arbres.iloc[0])}."
    with mpl.rc_context({"savefig.transparent": False, "savefig.facecolor": "white", "axes.facecolor": "white"}):
        fig = _figure(title, subtitle, height=5.3)
        ax = fig.add_axes([0.275, 0.20, 0.395, 0.5])
        ax.set_axisbelow(True)
        ax.set_ylim(2.5, -0.5)
        ax.set_xlim(0, medians.to_numpy().max() * 1.07)
        ax.spines[:].set_visible(False)
        ax.grid(axis="x", color=RULE)
        ax.set_yticks([])
        ax.tick_params(axis="x", length=0, labelcolor=MUTED, labelsize=11.5)
        ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(5, integer=True))
        ax.xaxis.set_major_formatter(lambda x, _: f"{_num(x, 0)} s")
        xcols = [0.766, 0.865, 0.98]
        for pos, text, color in zip(xcols, ["Avant", "Après", "Rapport"], [RUST, PETROL, INK], strict=True):
            fig.text(pos, 0.748, text, weight="bold", color=color, ha="right", fontsize=13)
        fig.text(0.02, 0.748, "Calcul chronométré", weight="bold", color=INK, fontsize=13)
        fig.text(0.275, 0.748, "Durée en secondes", weight="bold", color=INK, fontsize=13)
        for i, (label, (name, detail)) in enumerate(labels.items()):
            center = 0.70 - (i + 0.5) * 0.50 / 3
            fig.text(0.02, center + 0.025, name, color=INK, weight="bold", fontsize=13.5, va="center")
            fig.text(0.02, center - 0.03, detail, color=MUTED, fontsize=11.5, va="center")
            for j, (value, color) in enumerate(zip(medians.loc[label], (RUST, PETROL), strict=True)):
                ax.barh(i + (2 * j - 1) * 0.155, value, height=0.23, color=color)
                fig.text(xcols[j], center, _num(value, 3), color=color, ha="right", va="center", fontsize=13.5)
            fig.text(
                xcols[2],
                center,
                f"× {_num(ratios.loc[label])}",
                ha="right",
                va="center",
                color=INK,
                fontsize=14,
                weight="bold",
            )
        return _save(
            fig,
            results_dir,
            "bench_calcul",
            "La forêt fait partie des sept modèles. Les 32 portefeuilles utilisent les prévisions déjà calculées. Les durées ne s’additionnent pas.",
        )


if __name__ == "__main__":
    print(figure())
