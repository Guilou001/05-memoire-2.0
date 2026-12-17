"""Estimation chronologique des portefeuilles et comparaison avec les prix seuls.

Les paramètres sont choisis par erreur quadratique avant 2008 et gelés. Les modèles
sont ensuite réestimés chaque année. Les divisions combinatoires restent un diagnostic
distinct et ne servent ni à choisir les paramètres ni à construire les portefeuilles.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from memoire2 import metrics as mx
from memoire2 import portfolio as pf
from memoire2.data import read_prices_daily
from memoire2.models import MacroFactorDesign, grid, model_zoo
from memoire2.panel import build_panel, characteristics
from memoire2.validation import completed_months, contiguous_groups, cpcv_splits, walk_forward_splits

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"
TRAIN_END, VALID_END = "2004-01-01", "2008-01-01"
FEE = 0.001
SEED = 123


def _dates(panel: pd.DataFrame) -> pd.DatetimeIndex:
    return panel.index.get_level_values("date")


class _Fold:
    """Un seul échantillon d’apprentissage et un seul échantillon de prévision.

    Les modèles qui demandent les mêmes composantes partagent les matrices du pli
    courant. Une nouvelle paire de périodes impose une nouvelle estimation.
    """

    def __init__(self, panel: pd.DataFrame, train_dates, test_dates):
        dates = _dates(panel)
        train = panel.loc[dates.isin(train_dates)]
        test = panel.loc[dates.isin(test_dates)]
        cols = [c for c in panel.columns if c != "target"]
        self.train, self.test = train[cols], test[cols]
        self.target = train["target"].values
        self._matrices = {}

    def predict(self, pipe) -> pd.Series:
        model = clone(pipe)
        train, test = self.train, self.test
        if isinstance(model, Pipeline) and type(model[0]) is MacroFactorDesign:
            design = model[0]
            key = tuple(sorted(design.get_params().items()))
            if key not in self._matrices:
                fitted = design.fit_transform(train, self.target)
                projected = design.transform(test)
                fitted.flags.writeable = projected.flags.writeable = False
                self._matrices[key] = (fitted, projected)
            train, test = self._matrices[key]
            model = model[1:]
        model.fit(train, self.target)
        # Les arbres sont indépendants à l’estimation. Additionner ensuite leurs
        # prévisions dans l’ordre des arbres fixe les arrondis, même en cas d’égalité.
        if isinstance(model, Pipeline) and isinstance(model[-1], (RandomForestRegressor, ExtraTreesRegressor)):
            model[-1].set_params(n_jobs=1)
        return pd.Series(model.predict(test), index=self.test.index)


def select_hyperparameters(
    panel: pd.DataFrame, verbose: bool = True, *, records=None, fast=False
) -> tuple[dict, list[float]]:
    """Sélection sur les rendements entièrement connus avant le début du test."""
    dates = _dates(panel).unique().sort_values()
    train_dates = completed_months(dates, TRAIN_END)
    valid_dates = completed_months(dates[dates >= TRAIN_END], VALID_END)
    zoo, grids = model_zoo(), grid()
    # -1 utilise les processeurs disponibles selon joblib. Les bibliothèques
    # d’algèbre linéaire restent limitées à un fil dans run_country.
    jobs = int(os.environ.get("M2_TREE_JOBS", "-1"))
    for name in ("random_forest", "extra_trees"):
        zoo[name].set_params(est__n_jobs=jobs)
    fold = _Fold(panel, train_dates, valid_dates)
    frozen, trial_sharpes = {}, []
    for name, pipe in zoo.items():
        if pipe is None or (fast and name not in ("ridge", "hist_gb")):
            continue
        best_r2, best_params = -np.inf, {}
        for params in grids.get(name, [{}]):
            candidate = clone(pipe).set_params(**params)
            pred = fold.predict(candidate)
            r2 = mx.r2_oos_gkx(panel.loc[pred.index, "target"].values, pred.values)
            perf = pf.long_short_returns(
                pred.unstack("ticker"), panel.loc[pred.index, "target"].unstack("ticker"), fee=FEE
            )
            trial_sharpes.append(mx.sharpe_monthly(perf["net"]))
            if r2 > best_r2:
                best_r2, best_params = r2, params
        frozen[name] = clone(pipe).set_params(**best_params)
        if records is not None:
            records.append(
                {
                    "model": name,
                    "validation_r2": best_r2,
                    "train_from": train_dates.min(),
                    "train_to": train_dates.max(),
                    "valid_from": valid_dates.min(),
                    "valid_to": valid_dates.max(),
                    "params": json.dumps(best_params, sort_keys=True),
                }
            )
        if verbose:
            print(f"  {name}: {best_params} (R2 validation {best_r2:.4f})")
    return frozen, trial_sharpes


def walk_forward_predictions(panel: pd.DataFrame, frozen: dict) -> pd.DataFrame:
    """Prédictions hors échantillon 2008-2024, réentraînement annuel, une colonne par modèle + ensemble."""
    splits = walk_forward_splits(_dates(panel), first_test=VALID_END, step_months=12)
    predictions = {name: [] for name in frozen}
    for tr, te in splits:
        t0 = time.perf_counter()
        fold = _Fold(panel, tr, te)
        for name, pipe in frozen.items():
            predictions[name].append(fold.predict(pipe))
        print(f"  {te[0].year} : estimation des {len(frozen)} modèles en {time.perf_counter() - t0:.2f} s")
    out = pd.DataFrame({name: pd.concat(parts) for name, parts in predictions.items()})
    # Une prévision constante dans le mois contribue pour zéro au classement moyen.
    group = out.groupby(level="date")
    std = group.transform("std")
    z = ((out - group.transform("mean")) / std.where(std > 1e-12)).fillna(0.0)
    out["ensemble"] = z.mean(axis=1)
    return out


def cpcv_performance(
    panel: pd.DataFrame, frozen: dict, n_groups: int = 8, k_test: int = 2, embargo_months: int = 13
) -> pd.DataFrame:
    """Moyenne des ratios par bloc, sur les combinaisons où ce bloc est écarté.

    Pour limiter le recouvrement des historiques de prix, on écarte treize mois
    de chaque côté des blocs de test. Les données futures rendent cet exercice
    impropre à la mesure d’une performance en conditions réelles.
    """
    dates = _dates(panel)
    eval_panel = panel.loc[dates >= VALID_END]
    eval_dates = pd.DatetimeIndex(sorted(set(_dates(eval_panel))))
    blocs = contiguous_groups(eval_dates, n_groups)
    splits = cpcv_splits(eval_dates, n_groups, k_test, embargo_months)
    ratios = {name: [[] for _ in range(n_groups)] for name in frozen}
    for tr, te in splits:
        fold = _Fold(eval_panel, tr, te)
        wide_r = eval_panel.loc[fold.test.index, "target"].unstack("ticker")
        groups = blocs.loc[wide_r.index]
        for name, pipe in frozen.items():
            wide_p = fold.predict(pipe).unstack("ticker")
            net = pf.long_short_returns(wide_p, wide_r, fee=FEE)["net"]
            for g in groups.unique():
                ratios[name][int(g)].append(mx.sharpe_monthly(net[groups == g]))
    rows = {}
    for name, par_bloc in ratios.items():
        sharpes = [float(pd.Series(group).mean()) for group in par_bloc]
        rows[name] = sharpes
        print(
            f"  {name} : {len(splits)} paires de périodes regroupées en {n_groups} blocs disjoints, "
            f"Sharpe médian {pd.Series(sharpes).median():.2f}"
        )
    return pd.DataFrame(rows).T


def _write_forecasts(panel, label, results_dir, fast):
    records = []
    frozen, _ = select_hyperparameters(panel, records=records, fast=fast)
    preds = walk_forward_predictions(panel, frozen)
    joined = preds.join(panel["target"])
    if not np.isfinite(joined.to_numpy()).all() or not joined.index.equals(panel.loc[_dates(panel) >= VALID_END].index):
        raise ValueError("Les prévisions ne couvrent pas exactement les titres et mois attendus.")
    pd.DataFrame(records).to_csv(results_dir / "tables" / f"validation_{label}.csv", index=False)
    joined.to_parquet(results_dir / f"predictions_{label}.parquet")
    return joined, frozen


def _strategies(joined):
    realized = joined["target"].unstack("ticker")
    return {
        name: pf.long_short_returns(joined[name].unstack("ticker"), realized, fee=FEE)
        for name in joined
        if name != "target"
    }


def _metrics(name, perf, joined):
    net = perf["net"]
    row = {
        "model": name,
        "cagr_net": mx.cagr_monthly(net),
        "cagr_brut": mx.cagr_monthly(perf["gross"]),
        "sharpe_net": mx.sharpe_monthly(net),
        "sharpe_brut": mx.sharpe_monthly(perf["gross"]),
        "max_drawdown": mx.max_drawdown(net),
        "turnover_mensuel": float(perf["turnover"].mean()),
        "t_newey_west": mx.newey_west_tstat(net),
        "mois_actifs": int((perf["n_long"] > 0).sum()),
        "mois_total": len(net),
    }
    if name in joined.columns:
        if name != "ensemble":
            row["r2_oos"] = mx.r2_oos_gkx(joined["target"], joined[name])
        ranks = joined[name].unstack().rank(axis=1)
        actual = joined["target"].unstack().rank(axis=1)
        rho = ranks.corrwith(actual, axis=1)
        row["spearman_actif"] = rho.mean()
    return row


def _selection_statistics(frame, returns, country, table_dir):
    """Diagnostic de sélection entre les stratégies du test, toutes sur le même historique."""
    # Une stratégie sans positions sur une moitié des blocs n’a pas de
    # ratio comparable sur cette partition. Garder le même ensemble pour
    # toutes les partitions, sans imputer un ratio de zéro aux périodes vides.
    eligible = mx.comparable_candidates(returns)
    excluded = sorted(set(returns.columns) - set(eligible))
    returns = returns.loc[:, eligible]
    n = len(returns.columns)
    if n < 2:
        raise ValueError("Il faut au moins deux stratégies comparables.")
    sr = returns.apply(mx.sharpe_monthly)
    variance = float((sr / np.sqrt(12)).var(ddof=1))
    threshold = mx.expected_max_sharpe(n, variance) * np.sqrt(12)
    for name, net in returns.items():
        frame.loc[name, "dsr"] = mx.deflated_sharpe(
            sr[name],
            n_trials=n,
            n_obs=len(net),
            skew=float(net.skew()),
            kurt=float(net.kurt() + 3),
            sr_variance_across_trials=variance,
        )
        frame.loc[name, "sharpe_seuil_dsr"] = threshold
        frame.loc[name, "n_essais_dsr"] = n
    # Le choix sur quatre blocs et le classement sur les quatre autres se font
    # à partir des rendements mensuels concaténés, sans moyenner des ratios.
    partitions = mx.selection_partitions(returns)
    partitions.to_csv(table_dir / f"partitions_{country}.csv", index=False)
    summary = {
        "exclus": excluded,
        "pbo": float(partitions["below_median"].mean()),
        "n_configs": n,
        "n_blocs_disjoints": 8,
        "n_partitions": len(partitions),
        "niveau_nul_h0": mx.niveau_nul_pbo(n),
    }
    (table_dir / f"pbo_{country}.json").write_text(json.dumps(summary, indent=2) + "\n")


def summarize(country, panel, raw_dir, results_dir):
    """Rapports à partir des prévisions enregistrées, sans réestimer les modèles."""
    table_dir = results_dir / "tables"
    joined = pd.read_parquet(results_dir / f"predictions_{country}.parquet")
    prices = pd.read_parquet(results_dir / f"predictions_prix_{country}.parquet")
    pd.testing.assert_series_equal(prices.target, joined.target)
    perf = _strategies(joined)
    controls = _strategies(prices)
    net = pd.DataFrame({name: x["net"] for name, x in perf.items()})
    dates = net.index
    if not dates.equals(pd.date_range(VALID_END, dates.max(), freq="MS")):
        raise ValueError("Un mois manque dans le test chronologique.")
    realized = joined["target"].unstack("ticker")
    raw = read_prices_daily(country, raw_dir)
    chars = characteristics(raw)
    score = chars["mom_12_2"] / chars["vol_12m"].where(chars["vol_12m"] > 0)
    score.loc[dates, realized.columns].to_csv(table_dir / f"momentum_{country}.csv", index_label="date")
    perf["controle_momentum_vol"] = pf.momentum_vol_benchmark(
        panel.loc[joined.index], chars["mom_12_2"], chars["vol_12m"], fee=FEE
    )
    perf["equipondere_long_only"] = pf.equal_weight_returns(realized, fee=FEE)
    sessions = raw.index.to_series().resample("MS").first()
    calendar = pd.DataFrame({"achat": sessions.reindex(dates), "fin": sessions.shift(-1).reindex(dates)})
    if calendar.isna().any().any():
        raise ValueError("Le dernier rendement n’est pas encore observable.")
    calendar.to_csv(table_dir / f"calendrier_{country}.csv", index_label="date")
    details = []
    for group, data in [("macro", perf), ("prix", controls)]:
        for model, monthly in data.items():
            details.append(monthly.assign(model=model, variables=group if model in controls else "reference"))
    pd.concat(details).to_csv(table_dir / f"mensuel_{country}.csv", index_label="date")
    table = pd.DataFrame([_metrics(name, x, joined) for name, x in perf.items()]).set_index("model")
    _selection_statistics(table, net, country, table_dir)
    table.to_csv(table_dir / f"walk_forward_{country}.csv")
    pairs = []
    for name, monthly in controls.items():
        baseline = _metrics(name, monthly, prices)
        diff = perf[name]["net"] - monthly["net"]
        row = {
            "model": name,
            "cagr_prix": baseline["cagr_net"],
            "cagr_macro": table.loc[name, "cagr_net"],
            "moyenne_ecart_net": diff.mean(),
            "t_ecart_net": mx.newey_west_tstat(diff),
            "spearman_prix": baseline["spearman_actif"],
            "spearman_macro": table.loc[name, "spearman_actif"],
        }
        if name != "ensemble":
            gain = (prices.target - prices[name]) ** 2 - (joined.target - joined[name]) ** 2
            row.update(
                r2_prix=baseline["r2_oos"],
                r2_macro=table.loc[name, "r2_oos"],
                t_reduction_erreur=mx.newey_west_tstat(gain.groupby(level="date").mean()),
            )
        pairs.append(row)
    pd.DataFrame(pairs).to_csv(table_dir / f"comparaison_macro_{country}.csv", index=False)
    return table


def run_country(country: str, raw_dir: Path = RAW, results_dir: Path = RESULTS, fast: bool = False) -> pd.DataFrame:
    if country not in ("canada", "usa"):
        raise ValueError("Pays inconnu.")
    if fast:
        results_dir = results_dir / "essai"
    (results_dir / "tables").mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=1):
        panel = build_panel(country, raw_dir)
        print(country, panel.shape, _dates(panel).min(), _dates(panel).max())
        _, frozen = _write_forecasts(panel, country, results_dir, fast)
        prices = panel.drop(columns=[c for c in panel if c.startswith("m_")])
        _write_forecasts(prices, f"prix_{country}", results_dir, fast)
        table = summarize(country, panel, raw_dir, results_dir)
        print(table.round(4).to_string())
        if not fast:
            matrix = cpcv_performance(panel, frozen)
            matrix.to_csv(results_dir / "tables" / f"cpcv_sharpe_{country}.csv")
    return table
