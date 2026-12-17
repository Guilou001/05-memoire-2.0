"""Coûts des portefeuilles de 2008 à 2024. Calcul natif facultatif et contrôle de parité."""

import argparse
import tempfile
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from memoire2.frais import compile_kernel, fee_sweep
from memoire2.portfolio import _quantile_matrix
from memoire2.runner import RESULTS, ROOT


def inputs():
    data = {}
    for country in ("canada", "usa"):
        for source, prefix in (("macro", ""), ("prix", "prix_")):
            panel = pd.read_parquet(RESULTS / f"predictions_{prefix}{country}.parquet")
            y = panel["target"].unstack("ticker")
            if not y.index.equals(pd.date_range("2008-01", "2024-04", freq="MS")):
                raise ValueError("Les 196 mois doivent être consécutifs.")
            for name in panel.drop(columns="target"):
                scores = panel[name].unstack("ticker").reindex_like(y).to_numpy()
                if not np.isfinite(scores).all():
                    raise ValueError("Une prévision manque.")
                data[country, source, name] = (_quantile_matrix(scores, 0.2), y.to_numpy())
    return data


def simulate(data, rates, kernel=None):
    return {k: fee_sweep(*x, rates, kernel) for k, x in data.items()}


def benchmark(data, rates, kernel, native, destination):
    base = simulate(data, rates)
    err = max(np.abs(base[k] - native[k]).max() for k in data)
    if err > 1e-13:
        raise ValueError("Les résultats C++ ne reproduisent pas la référence.")
    timings = []
    for i in range(10):
        times = {}
        for name in ["numpy", "cpp"] if i % 2 == 0 else ["cpp", "numpy"]:
            start = perf_counter()
            simulate(data, rates, kernel if name == "cpp" else None)
            times[name] = perf_counter() - start
        timings.append(
            {"repetition": i + 1, **times, "ecart_max": err, "portefeuilles": len(data), "tarifs": len(rates)}
        )
    measures = pd.DataFrame(timings)
    print(measures.median())
    measures.to_csv(destination, index=False)


def run(cpp: bool, verify: bool):
    data = inputs()
    rates = np.arange(0, 20.01, 0.5) / 10000
    if cpp or verify:
        with tempfile.TemporaryDirectory() as tmp:
            kernel = compile_kernel(ROOT / "native" / "frais.cpp", Path(tmp))
            base = simulate(data, rates, kernel)
            if verify:
                trials = RESULTS / "essai"
                trials.mkdir(exist_ok=True)
                benchmark(data, rates, kernel, base, trials / "bench_frais.csv")
    else:
        base = simulate(data, rates)
    rows = []
    for (country, source, model), monthly in base.items():
        cagr = np.expm1(np.log1p(monthly).mean(axis=0) * 12)
        for fee, value in zip(rates, cagr, strict=True):
            rows.append((country, source, model, fee, value))
    table = pd.DataFrame(rows, columns=["pays", "variables", "modele", "frais", "cagr"])
    table.to_csv(RESULTS / "tables" / "frais.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpp", action="store_true", help="Calculer avec le noyau en C++17.")
    parser.add_argument("--benchmark", action="store_true", help="Mesurer les deux noyaux et vérifier les résultats.")
    args = parser.parse_args()
    run(args.cpp, args.benchmark)
