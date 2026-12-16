"""Donner à tous les titres la même prévision, en conservant la moyenne prévue du mois.

Le classement disparaît entièrement. Les erreurs sont évaluées sur les mêmes
rendements, sans réestimation et sans transférer une information entre deux mois.
"""

from pathlib import Path

import pandas as pd

from memoire2.metrics import r2_oos_gkx
from memoire2.runner import RESULTS


def decompose(joined: pd.DataFrame) -> pd.DataFrame:
    """Le R² global et le R² des écarts à la moyenne ont des dénominateurs différents."""
    actual = joined.target
    relative = actual - actual.groupby(level="date").transform("mean")
    rows = []
    for name in joined.columns:
        if name in ("target", "ensemble"):
            continue
        forecast = joined[name]
        common = forecast.groupby(level="date").transform("mean")
        full = r2_oos_gkx(actual, forecast)
        pooled = r2_oos_gkx(actual, common)
        rows.append(
            {
                "model": name,
                "r2_individuel": full,
                "r2_commun": pooled,
                "gain_r2": full - pooled,
                "r2_relatif": r2_oos_gkx(relative, forecast - common),
            }
        )
    return pd.DataFrame(rows)


def main(root: Path = RESULTS) -> None:
    rows = []
    for country in ("canada", "usa"):
        for variables, prefix in (("macro", ""), ("prix", "prix_")):
            data = pd.read_parquet(root / f"predictions_{prefix}{country}.parquet")
            rows.append(decompose(data).assign(country=country, variables=variables))
    pd.concat(rows).to_csv(root / "tables" / "placebo.csv", index=False)


if __name__ == "__main__":
    main()
