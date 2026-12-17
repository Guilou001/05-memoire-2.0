"""Sensibilité à la composition des 49 portefeuilles sectoriels de Kenneth French."""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from memoire2 import metrics as mx
from memoire2.models import model_zoo
from memoire2.portfolio import long_short_returns
from memoire2.runner import FEE, RAW, RESULTS, walk_forward_predictions
from memoire2.survie import (
    FILE,
    URL,
    daily_returns,
    delay_prices,
    delayed_forecast,
    direct_outcomes,
    read_sectors,
    sector_panel,
)
from memoire2.vintages_us import download_vintages, load_vintages

DIGEST = {
    "value": "5879b084d2687b91f04b7afcd4579dcbd15543b90725e2812076ab3347a5f20b",
    "equal": "31f090ace43e6fa5f6432498b759b190c982509cea938970c162e511c806ef9a",
}


def compare(panel: pd.DataFrame, indicators: dict, seed: int, weighting: str, *, delayed: bool = False):
    """Conserve la même règle de sélection et les mêmes frais pour chaque variante."""
    model = model_zoo(seed=seed)["extra_trees"].set_params(est__n_jobs=1)
    realized = panel["target"].unstack().loc["2008-01":]
    summaries, monthly = [], []
    for label in ("prix", "historique", "revise_dates"):
        macro = indicators[label]
        design = panel if macro is None else panel.join(macro, on="date", validate="many_to_one")
        if design.isna().any().any():
            raise ValueError("Les indicateurs ne couvrent pas les mêmes dates.")
        if delayed:
            pred = delayed_forecast(model, design)
        else:
            pred = walk_forward_predictions(design, {"extra_trees": model})["extra_trees"].unstack()
        if not pred.index.equals(realized.index) or not pred.columns.equals(realized.columns):
            raise ValueError("Les prévisions ne couvrent pas les mêmes secteurs et les mêmes dates.")
        if not np.isfinite(pred.to_numpy()).all():
            raise ValueError("Prévision non finie.")
        perf = long_short_returns(pred, realized, fee=FEE)
        errors = (realized - pred).pow(2).mean(axis=1)
        if label == "prix":
            base_errors, base_net = errors, perf.net
        rho = pred.rank(axis=1).corrwith(realized.rank(axis=1), axis=1)
        meta = {"ponderation": weighting, "graine": seed, "variables": label}
        summaries.append(
            dict(
                **meta,
                mois=len(perf),
                secteurs=len(pred.columns),
                r2=mx.r2_oos_gkx(realized, pred),
                spearman=rho.mean(),
                cagr_brut=mx.cagr_monthly(perf.gross),
                cagr_net=mx.cagr_monthly(perf.net),
                sharpe_net=mx.sharpe_monthly(perf.net),
                rotation=perf.turnover.mean(),
                ecart_mensuel=(perf.net - base_net).mean(),
                t_ecart_net=mx.newey_west_tstat(perf.net - base_net),
                t_reduction_erreur=mx.newey_west_tstat(base_errors - errors),
            )
        )
        monthly.append(perf.assign(**meta, spearman=rho, eqm=errors, moyenne_carres=realized.pow(2).mean(axis=1)))
    return pd.DataFrame(summaries), pd.concat(monthly)


def verify_calendar(prices: pd.DataFrame, tables: Path) -> None:
    """Les 196 entrées et sorties doivent coïncider avec celles des actions américaines."""
    official = pd.read_csv(tables / "calendrier_usa.csv", parse_dates=["date", "achat", "fin"], index_col="date")
    sessions = prices.index.to_series().resample("MS").first()
    calendar = pd.DataFrame({"achat": sessions, "fin": sessions.shift(-1)}).loc["2008-01":"2024-04"]
    if len(calendar) != 196 or not np.array_equal(official.to_numpy(), calendar.to_numpy()):
        raise ValueError("Calendrier différent de celui des actions américaines.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Télécharger les archives manquantes.")
    parser.add_argument("--new-vintage", action="store_true", help="Autoriser une archive sectorielle révisée.")
    control = parser.add_mutually_exclusive_group()
    control.add_argument(
        "--direct", action="store_true", help="Composer les rendements au lieu de diviser les indices."
    )
    control.add_argument(
        "--delayed", action="store_true", help="Limiter les cours et les cibles connues à la fin de t−4."
    )
    args = parser.parse_args()
    path = RAW / FILE
    if args.download:
        RAW.mkdir(exist_ok=True, parents=True)
        download_vintages(RAW, end="2024-04")
        if not path.exists():
            with urllib.request.urlopen(URL, timeout=60) as stream:
                path.write_bytes(stream.read())
    panels, _ = load_vintages(RAW, end="2024-04")
    indicators = {"prix": None, "historique": panels["historique"], "revise_dates": panels["revise_dates"]}
    tables = RESULTS / "tables"
    all_stats, all_months = [], []
    for weighting, digest in DIGEST.items():
        if (args.delayed or args.direct) and weighting != "value":
            continue
        prices = read_sectors(path, weighting=weighting)
        if prices.attrs["sha256"] != digest and not args.new_vintage:
            raise ValueError("Archive sectorielle révisée. Pour la tester séparément, ajouter --new-vintage.")
        verify_calendar(prices, tables)
        panel = sector_panel(prices)
        if args.delayed:
            panel = delay_prices(panel)
        if args.direct:
            y = direct_outcomes(daily_returns(path, weighting=weighting)).stack().reindex(panel.index)
            delta = np.abs(y.to_numpy() - panel.target.to_numpy())
            if not np.isfinite(delta).all() or delta.max() > 1e-12:
                raise ValueError("Le calcul direct et le quotient des indices divergent.")
            panel["target"] = y
        seeds = (123,) if args.delayed or args.direct else (123, 124)
        for seed in seeds:
            with threadpool_limits(limits=1):
                summary, details = compare(panel, indicators, seed, weighting, delayed=args.delayed)
            if args.direct:
                summary["max_abs_ecart_cible"] = delta.max()
            all_stats.append(summary.assign(sha256=prices.attrs["sha256"]))
            all_months.append(details)
            print(summary.round(5).to_string(index=False))
    dest = RESULTS / "essai" if args.new_vintage else tables
    dest.mkdir(parents=True, exist_ok=True)
    suffix = "_delai" if args.delayed else "_direct" if args.direct else ""
    pd.concat(all_stats).to_csv(dest / f"survie_secteurs{suffix}.csv", index=False)
    pd.concat(all_months).to_csv(dest / f"survie_mensuel{suffix}.csv", index_label="date")


if __name__ == "__main__":
    main()
