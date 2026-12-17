"""Quatorze comparaisons appariées de précision, une par couple pays et modèle."""

import pandas as pd
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

from memoire2.metrics import newey_west_tstat
from memoire2.runner import RESULTS


def table():
    rows = []
    for country in ("canada", "usa"):
        macro = pd.read_parquet(RESULTS / f"predictions_{country}.parquet")
        price = pd.read_parquet(RESULTS / f"predictions_prix_{country}.parquet")
        pd.testing.assert_series_equal(macro.target, price.target)
        for name in macro.columns.drop(["ensemble", "target"]):
            gain = (price.target - price[name]) ** 2 - (macro.target - macro[name]) ** 2
            if not gain.groupby(level="date").count().eq(50).all():
                raise ValueError("Les 50 actions sont nécessaires chaque mois.")
            monthly = gain.groupby(level="date").mean()
            if len(monthly) != 196:
                raise ValueError("Les modèles ne couvrent pas les 196 mois.")
            t = newey_west_tstat(monthly, lags=6)
            rows.append(
                dict(
                    pays=country,
                    modele=name,
                    mois=len(monthly),
                    gain_mse=monthly.mean(),
                    statistique=t,
                    p_bilaterale=2 * norm.sf(abs(t)),
                )
            )
    result = pd.DataFrame(rows)
    result["p_holm"] = multipletests(result.p_bilaterale, method="holm")[1]
    return result


if __name__ == "__main__":
    out = table()
    out.to_csv(RESULTS / "tables/comparaisons.csv", index=False)
    print(out.nsmallest(3, "p_bilaterale"))
