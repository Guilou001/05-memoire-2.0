"""Mesures comparées des calculs de la version 3840b75 et des calculs actuels.

La simulation des portefeuilles utilise les quatre fichiers publics de prévisions.
L’option --modeles requiert les fichiers bruts du Canada.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import tempfile
from math import fsum
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from joblib import effective_n_jobs
from sklearn.base import clone
from threadpoolctl import threadpool_limits

from memoire2.data import BENCHMARKS, FILES, MACRO_FILES
from memoire2.models import model_zoo
from memoire2.panel import build_panel
from memoire2.portfolio import long_short_returns
from memoire2.runner import RAW, RESULTS, _Fold
from memoire2.validation import walk_forward_splits


def _old_weights(row):
    """Classement par ligne de la version 3840b75, au seuil de 20 %."""
    scores = row.to_numpy(dtype=float, na_value=np.nan)
    valid = scores[np.isfinite(scores)]
    if len(valid) < 2 or valid.max() == valid.min():
        return pd.Series(0.0, index=row.index)
    n = min(max(round(len(valid) * 0.2), 1), len(valid) // 2)
    ranked = np.sort(valid)

    def side(threshold, better):
        selected = better & np.isfinite(scores)
        tied = scores == threshold
        slots = n - selected.sum()
        return (selected + tied * (slots / tied.sum())) / n

    return pd.Series(
        side(ranked[-n], scores > ranked[-n]) - side(ranked[n - 1], scores < ranked[n - 1]), index=row.index
    )


def _old_portfolio(predictions, realized):
    """Calcul mensuel de 3840b75 sur les dates contiguës des prévisions publiées."""
    weights = predictions.apply(_old_weights, axis=1)
    realized = realized.reindex(index=weights.index, columns=weights.columns)
    monthly = realized.to_numpy(dtype=float, na_value=np.nan)
    targets = weights.to_numpy(dtype=float)
    monthly = np.where(targets != 0, monthly, 0.0)
    rows = []
    previous = np.zeros(len(weights.columns))
    for w, returns in zip(targets, monthly, strict=True):
        turnover = fsum(np.abs(w - previous))
        gross = fsum(w * returns)
        net = gross - 0.001 * turnover
        rows.append((gross, net, turnover, int((w > 0).sum()), int((w < 0).sum())))
        previous = w * (1 + returns) / (1 + net)
    return pd.DataFrame(rows, index=weights.index, columns=["gross", "net", "turnover", "n_long", "n_short"])


def _cases():
    """32 simulations de 196 mois, sans I/O dans la partie chronométrée."""
    cases = []
    for label in ("canada", "usa", "prix_canada", "prix_usa"):
        predictions = pd.read_parquet(RESULTS / f"predictions_{label}.parquet")
        realized = predictions.pop("target").unstack("ticker")
        if not realized.index.equals(pd.date_range("2008-01-01", "2024-04-01", freq="MS")):
            raise ValueError("L’historique attendu couvre janvier 2008 à avril 2024.")
        for _, series in predictions.items():
            cases.append((series.unstack("ticker"), realized))
    if len(cases) != 32:
        raise ValueError("Il faut huit stratégies par pays et par ensemble de variables.")
    return cases


def _panel(country="canada"):
    # Arrêt explicite des cours et des indicateurs en avril 2024.
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        for name in (FILES[country], BENCHMARKS[country], MACRO_FILES[country][0]):
            with (RAW / name).open() as src, (directory / name).open("w") as dst:
                header = next(src)
                dst.write(header)
                sep = ";" if ";" in header else ","
                for row in src:
                    date = row.split(sep, 1)[0]
                    if date.strip().lower().rstrip(":") in {"tcode", "transform"}:
                        dst.write(row)
                        continue
                    if "/" in date:
                        m, d, y = map(int, date.split("/"))
                        date = f"{y:04d}-{m:02d}-{d:02d}"
                    if date > "2024-04-30":
                        break
                    dst.write(row)
        return build_panel(country, directory)


def _models(panel, names, jobs):
    dates = panel.index.get_level_values("date")
    train_dates, test_dates = next(
        (tr, te) for tr, te in walk_forward_splits(dates, "2008-01-01") if te[0].year == 2015
    )
    params = pd.read_csv(RESULTS / "tables/validation_canada.csv").set_index("model")
    old = {k: v.set_params(**json.loads(params.loc[k, "params"])) for k, v in model_zoo().items() if k in names}
    new = {name: clone(pipe) for name, pipe in old.items()}
    for name in {"random_forest", "extra_trees"} & set(new):
        new[name].set_params(est__n_jobs=jobs)

    def baseline():
        forecasts = {}
        for name, pipe in old.items():
            dates = panel.index.get_level_values("date")
            train = panel.loc[dates.isin(train_dates)]
            test = panel.loc[dates.isin(test_dates)]
            cols = [c for c in panel if c != "target"]
            model = clone(pipe).fit(train[cols], train.target.values)
            forecasts[name] = pd.Series(model.predict(test[cols]), index=test.index)
        return pd.DataFrame(forecasts)

    def optimized():
        fold = _Fold(panel, train_dates, test_dates)
        return pd.DataFrame({name: fold.predict(pipe) for name, pipe in new.items()})

    ref = pd.read_parquet(RESULTS / "predictions_canada.parquet").loc["2015", list(old)]
    if not ref.index.equals(panel.index[dates.isin(test_dates)]) or int(dates.isin(train_dates).sum()) != 8300:
        raise ValueError("La période ou le nombre de titres diffère du calcul de référence.")
    return baseline, optimized, ref


def _measure(name, before, after, repetitions, reference=None):
    """Alterne l’ordre. La première paire sert à charger les bibliothèques."""
    for i in range(repetitions + 1):
        tasks = [("avant", before), ("apres", after)]
        if i % 2 == 0:
            tasks.reverse()
        outputs = {}
        row = {"calcul": name, "repetition": i, "ordre": tasks[0][0]}
        for label, task in tasks:
            start = perf_counter()
            outputs[label] = task()
            row[f"{label}_s"] = perf_counter() - start
        a, b = outputs["avant"], outputs["apres"]
        if reference is None:
            pd.testing.assert_frame_equal(a, b, check_exact=True)
        else:
            for predictions in (a, b):
                pd.testing.assert_frame_equal(predictions, reference, atol=1e-12, rtol=0)
                pd.testing.assert_frame_equal(
                    predictions.groupby(level="date").rank(), reference.groupby(level="date").rank(), check_exact=True
                )
        row["ecart_max"] = np.max(np.abs(a.to_numpy() - b.to_numpy()))
        if i:
            print(name, i, round(row["avant_s"], 3), round(row["apres_s"], 3), flush=True)
            yield row


def _verify_forests(country, jobs):
    """Confronte les prévisions réestimées aux prévisions publiées avant optimisation."""
    full = _panel(country)
    prices = full.drop(columns=full.filter(regex="^m_").columns)
    for label, panel in [(country, full), (f"prix_{country}", prices)]:
        params = pd.read_csv(RESULTS / "tables" / f"validation_{label}.csv").set_index("model")
        reference = pd.read_parquet(RESULTS / f"predictions_{label}.parquet").loc[:"2024-03"]
        models = {
            name: model_zoo()[name].set_params(est__n_jobs=jobs, **json.loads(params.loc[name, "params"]))
            for name in ("random_forest", "extra_trees")
        }
        blocks = []
        for tr, te in walk_forward_splits(panel.index.get_level_values("date"), "2008-01-01"):
            fold = _Fold(panel, tr, te)
            blocks.append(pd.DataFrame({name: fold.predict(model) for name, model in models.items()}))
        actual = pd.concat(blocks)
        pd.testing.assert_frame_equal(actual, reference[list(models)], atol=1e-12, rtol=0)
        realized = reference.target.unstack("ticker")
        pd.testing.assert_series_equal(reference.target, panel.loc[actual.index, "target"], check_exact=True)
        for name in models:
            baseline = reference[name].unstack("ticker")
            scores = actual[name].unstack("ticker")
            old = _old_portfolio(baseline, realized)
            new = long_short_returns(scores, realized)
            pd.testing.assert_frame_equal(baseline.rank(axis=1), scores.rank(axis=1), check_exact=True)
            pd.testing.assert_frame_equal(old, new, check_exact=True)
            yield {
                "pays": country,
                "variables": "macro" if label == country else "prix",
                "modele": name,
                "premier_mois": scores.index.min(),
                "dernier_mois": scores.index.max(),
                "previsions": scores.size,
                "ecart_max": np.max(np.abs(scores.to_numpy() - baseline.to_numpy())),
                "rangs_differents": int((scores.rank(axis=1) != baseline.rank(axis=1)).to_numpy().sum()),
                "ecart_net_max": (new.net - old.net).abs().max(),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--modeles", action="store_true")
    mode.add_argument("--verifier-forets", action="store_true")
    parser.add_argument("--repetitions", type=int, default=6)
    parser.add_argument("--sortie", type=Path, help="Chemin d’un nouveau fichier CSV")
    args = parser.parse_args()
    if args.repetitions < 2:
        parser.error("Deux répétitions au minimum pour intervertir l’ordre des mesures.")
    jobs = int(os.environ.get("M2_TREE_JOBS", "-1"))
    if args.verifier_forets:
        with threadpool_limits(limits=1):
            table = pd.DataFrame(row for country in ("canada", "usa") for row in _verify_forests(country, jobs))
        print(table.to_string(index=False))
        if args.sortie:
            table.to_csv(args.sortie, index=False)
        return
    cases = _cases()

    def simulate(engine):
        return pd.concat([engine(x, y) for x, y in cases], ignore_index=True)

    with threadpool_limits(limits=1):
        rows = list(
            _measure(
                "portefeuille", lambda: simulate(_old_portfolio), lambda: simulate(long_short_returns), args.repetitions
            )
        )
        if args.modeles:
            panel = _panel()
            for label, names in (
                ("foret", ["random_forest"]),
                ("sept_modeles", [k for k, v in model_zoo().items() if v is not None]),
            ):
                before, after, ref = _models(panel, names, jobs)
                rows.extend(_measure(label, before, after, args.repetitions, ref))
    results = pd.DataFrame(rows).assign(
        fils_arbres=effective_n_jobs(jobs),
        systeme=platform.system(),
        architecture=platform.machine(),
        python=platform.python_version(),
        sklearn=sklearn.__version__,
        numpy=np.__version__,
        pandas=pd.__version__,
    )
    medians = results.groupby("calcul")[["avant_s", "apres_s"]].median()
    print(medians.assign(acceleration=medians.avant_s / medians.apres_s))
    if args.sortie:
        results.to_csv(args.sortie, index=False)


if __name__ == "__main__":
    main()
