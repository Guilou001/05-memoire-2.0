"""Sensibilités après fixation du protocole. Les résultats principaux restent inchangés."""

import pandas as pd
from threadpoolctl import threadpool_limits

from memoire2.hors_periode import paired_interval, protocol, retrospective
from memoire2.runner import RAW, RESULTS, ROOT

if __name__ == "__main__":
    tables = RESULTS / "tables"
    spec = protocol(ROOT / "docs/protocole.json")
    rows = []
    with threadpool_limits(limits=1):
        for cutoff in ("2024-04", "2024-02"):
            for rounding in (False, True):
                scenario = spec | {"train": [spec["train"][0], cutoff]}
                summary, _, interval = retrospective(RAW, scenario, original_precision=rounding)
                returns = summary.set_index("variante").cagr_net
                rows.append(
                    dict(
                        fin=cutoff,
                        arrondi=rounding,
                        prix=returns.prix,
                        historique=returns.historique,
                        **interval.iloc[0].to_dict(),
                    )
                )
    df = pd.DataFrame(rows)
    df.to_csv(tables / "hors_periode_sensibilite.csv", index=False)
    print(df.round(6).to_string(index=False))
    # L'unité statistique est le mois. Les tirages ne créent aucune information temporelle supplémentaire.
    ca = pd.read_csv(tables / "vintages_ca_mensuel.csv")
    pairs = []
    for v in ("prix", "revise_dates", "revise"):
        for measure in ("net", "mse"):
            pivot = ca.pivot(index=["date", "seed"], columns="variante", values=measure)
            delta = (pivot.historique - pivot[v]) * (1 if measure == "net" else -1)
            dif = delta.groupby("date").mean()
            result = paired_interval(dif, {"hac_lags": 6, "critical": 1.96})
            result["gain"] = result.pop("gain_mse")
            pairs.append(dict(contre=v, mesure=measure, **result))
    df = pd.DataFrame(pairs)
    df.to_csv(tables / "vintages_ca_intervalles.csv", index=False)
    print(df.round(6).to_string(index=False))
