"""Comparaison appariée des millésimes, mêmes titres et paramètres au sein d'un pays."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, cpu_count, delayed, parallel_config

from memoire2.data import execution_prices, read_prices_daily
from memoire2.metrics import cagr_monthly, newey_west_tstat, r2_oos_gkx
from memoire2.models import model_zoo
from memoire2.panel import characteristics, rank_normalize
from memoire2.portfolio import _quantile_matrix, long_short_returns
from memoire2.validation import walk_forward_splits


def stocks(raw_dir: Path, country: str) -> pd.DataFrame:
    """Prix seuls, sans consulter les séries économiques du mémoire."""
    prices = read_prices_daily(country, raw_dir).loc[:"2024-05"]
    trades = execution_prices(prices)
    panel = pd.DataFrame({k: rank_normalize(s).stack() for k, s in characteristics(prices).items()}).dropna()
    panel.index.names = ["date", "ticker"]
    panel = panel.sort_index().loc[:"2024-04"]
    panel["target"] = trades.shift(-1).div(trades).sub(1).stack().reindex(panel.index)
    if not panel.index.is_unique or not np.isfinite(panel.values).all():
        raise ValueError("Données de marché incomplètes ou dupliquées.")
    return panel


def predict(panel: pd.DataFrame, seed: int, first: str) -> pd.DataFrame:
    """Une estimation par année. Les paramètres sont fixés avant la comparaison."""
    dates = panel.index.get_level_values("date")
    features = panel.drop(columns="target")
    forecasts = []
    for train_dates, test_dates in walk_forward_splits(dates, first):
        train, test = dates.isin(train_dates), dates.isin(test_dates)
        estimator = model_zoo(seed=seed)["extra_trees"].set_params(
            est__n_jobs=1, est__min_samples_leaf=50, est__n_estimators=300, est__max_features=0.3
        )
        estimator.fit(features.loc[train], panel.target.loc[train].values)
        forecasts.append(pd.Series(estimator.predict(features.loc[test]), index=panel.index[test]))
    return pd.concat(forecasts).unstack("ticker")


def shared_positions(left: pd.DataFrame, right: pd.DataFrame):
    """Places communes sur chaque côté, en fraction de place lorsqu’un seuil comporte des ex æquo."""
    if not left.index.equals(right.index) or not left.columns.equals(right.columns):
        raise ValueError("Les mois et titres des deux prévisions doivent coïncider.")
    if left.shape[1] != 50 or not left.columns.is_unique or not left.index.is_unique:
        raise ValueError("L’étude requiert cinquante titres distincts par mois.")
    if not (np.isfinite(left.to_numpy()).all() and np.isfinite(right.to_numpy()).all()):
        raise ValueError("Il manque une prévision.")
    a, b = (_quantile_matrix(table.to_numpy(), 0.2) for table in (left, right))
    common = pd.DataFrame(index=left.index)
    common["achats"] = np.minimum(a.clip(min=0), b.clip(min=0)).sum(axis=1) * 10
    common["ventes"] = np.minimum((-a).clip(min=0), (-b).clip(min=0)).sum(axis=1) * 10
    common["inversions"] = ((a * b) < 0).sum(axis=1)
    return common


def compare(
    raw_dir: Path, out: Path, country: str, vintages: dict[str, pd.DataFrame], calendar: pd.DataFrame, first: str
):
    """Évalue le même modèle sur les prix seuls et sur trois ensembles macroéconomiques."""
    code = {"canada": "ca", "usa": "us"}[country]
    stock = stocks(raw_dir, country).loc[calendar.index.min() :]
    dates = stock.index.get_level_values("date").unique()
    for frame in (calendar, *vintages.values()):
        if not dates.equals(frame.index) or not frame.index.is_unique or frame.isna().any().any():
            raise ValueError("Calendrier incomplet.")
    observed = stock.target.unstack("ticker").loc[first:]
    required = pd.date_range(first, "2024-04", freq="MS")
    if observed.shape != (len(required), 50) or not observed.index.equals(required) or observed.isna().any().any():
        raise ValueError("Les 50 titres doivent être présents chaque mois.")
    out.mkdir(parents=True, exist_ok=True)
    summary, monthly, shared = [], [], []
    variants = {"prix": stock, **{k: stock.join(frame, on="date") for k, frame in vintages.items()}}
    seeds = range(123, 143 if country == "canada" else 125)
    # Un seul fil de calcul par estimation. Les tirages sont indépendants au sein de chaque période.
    jobs = int(os.environ.get("M2_VINTAGE_JOBS", min(4, cpu_count())))
    with parallel_config(backend="loky", inner_max_num_threads=1):
        forecasts = iter(
            Parallel(n_jobs=jobs)(delayed(predict)(panel, seed, first) for seed in seeds for panel in variants.values())
        )
    for seed in seeds:
        measures = {}
        aligned = {}
        for label in variants:
            forecast = next(forecasts)
            if not forecast.index.equals(observed.index) or not forecast.columns.equals(observed.columns):
                raise ValueError("Les prévisions doivent porter sur les mêmes titres et les mêmes mois.")
            if not np.isfinite(forecast.values).all():
                raise ValueError("Prévision non finie.")
            if label in ("historique", "revise_dates"):
                aligned[label] = forecast
            perf = long_short_returns(forecast, observed, fee=0.001)
            perf["mse"] = ((forecast - observed) ** 2).mean(axis=1)
            perf["r2_denom"] = (observed**2).mean(axis=1)
            perf["spearman"] = forecast.rank(axis=1).corrwith(observed.rank(axis=1), axis=1)
            measures[label] = perf
            monthly.append(perf.assign(seed=seed, variante=label))
            print(seed, label, r2_oos_gkx(observed, forecast), cagr_monthly(perf.net), flush=True)
        shared.append(shared_positions(aligned["historique"], aligned["revise_dates"]).assign(seed=seed))
        historical = measures["historique"]
        for label, perf in measures.items():
            summary.append(
                {
                    "seed": seed,
                    "variante": label,
                    "mois": len(perf),
                    "titres": observed.shape[1],
                    "r2": 1 - perf.mse.sum() / perf.r2_denom.sum(),
                    "cagr_brut": cagr_monthly(perf.gross),
                    "cagr_net": cagr_monthly(perf.net),
                    "spearman": perf.spearman.mean(),
                    "t_ecart_net": newey_west_tstat(perf.net - historical.net),
                    "t_gain_precision": newey_west_tstat(historical.mse - perf.mse),
                }
            )
    pd.DataFrame(summary).to_csv(out / f"vintages_{code}.csv", index=False)
    pd.concat(monthly).to_csv(out / f"vintages_{code}_mensuel.csv", index_label="date")
    pd.concat(shared).to_csv(out / f"vintages_{code}_positions.csv", index_label="date")
    calendar.to_csv(out / f"vintages_{code}_calendrier.csv")
