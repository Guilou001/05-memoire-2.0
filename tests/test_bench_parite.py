"""Vérifications indépendantes du traitement par lot et de l’estimation par période."""

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone

from memoire2.metrics import sharpe_monthly
from memoire2.models import MacroFactorDesign, model_zoo
from memoire2.portfolio import _quantile_matrix, long_short_returns
from memoire2.runner import _Fold, cpcv_performance, walk_forward_predictions


@pytest.mark.parametrize("fraction", [0.01, 0.2, 0.25, 0.5])
def test_weights_against_counting_better_scores(fraction):
    """Référence sans tri. Pour chaque titre, on compte ses concurrents."""
    rng = np.random.default_rng(84)
    scores = rng.choice([np.nan, np.inf, -np.inf, 0, 1, 2, 3], size=(50, 29))
    scores[0] = np.nan
    scores[1] = np.inf
    scores[1, 0] = 1
    scores[2] = 3
    scores[3] = np.nan
    scores[3, :10] = np.arange(10)
    expected = np.zeros_like(scores)
    for i, row in enumerate(scores):
        valid = row[np.isfinite(row)]
        if len(valid) < 2:
            continue
        n = min(len(valid) // 2, max(1, round(fraction * len(valid))))
        for j in np.flatnonzero(np.isfinite(row)):
            ties = (valid == row[j]).sum()
            buys = min(ties, max(0, n - (valid > row[j]).sum()))
            sales = min(ties, max(0, n - (valid < row[j]).sum()))
            expected[i, j] = (buys - sales) / (n * ties)
    np.testing.assert_allclose(_quantile_matrix(scores, fraction), expected, atol=2e-16, rtol=0)


@pytest.fixture
def panel():
    rng = np.random.default_rng(15)
    dates = pd.date_range("2004-01-01", "2009-12-01", freq="MS")
    index = pd.MultiIndex.from_product([dates, list("ABCDEF")], names=["date", "ticker"])
    data = pd.DataFrame(rng.normal(size=(len(index), 3)), index=index, columns=["mom_1", "vol_1m", "target"])
    data["target"] *= 0.05
    for i in range(4):
        data[f"m_{i}"] = np.repeat(rng.normal(size=len(dates)), 6)
    return data


def _reference(pipe, train, test):
    """Le pipeline complet réestime seul ses transformations, sans matrice partagée."""
    model = clone(pipe).fit(train.drop(columns="target"), train.target.to_numpy())
    return pd.Series(model.predict(test.drop(columns="target")), index=test.index)


def test_reuse_only_if_period_and_design_match(panel, monkeypatch):
    zoo = model_zoo()
    models = {
        "ridge": zoo["ridge"],
        "elastic_net": zoo["elastic_net"],
        "other_pca": clone(zoo["ridge"]).set_params(design__n_factors=1),
    }
    # Au début de janvier, le rendement de décembre n’est pas encore réalisé.
    expected = {}
    for name, pipe in models.items():
        expected[name] = pd.concat(
            [_reference(pipe, panel.loc[: f"{year - 1}-11"], panel.loc[str(year)]) for year in [2008, 2009]]
        )
    fits = []
    original = MacroFactorDesign.fit

    def record(self, x, y=None):
        fits.append((x.index.max()[0].strftime("%Y-%m"), self.n_factors))
        return original(self, x, y)

    monkeypatch.setattr(MacroFactorDesign, "fit", record)
    new = walk_forward_predictions(panel, models)
    assert fits == [("2007-11", 8), ("2007-11", 1), ("2008-11", 8), ("2008-11", 1)]
    pd.testing.assert_frame_equal(new[list(models)], pd.DataFrame(expected), check_exact=True)


@pytest.mark.parametrize("name", ["random_forest", "extra_trees"])
def test_parallel_trees_match_serial_and_leave_input_pipeline_unfitted(panel, name):
    pipe = model_zoo()[name].set_params(est__n_estimators=25, est__min_samples_leaf=3, est__n_jobs=2)
    train, test = panel.loc[:"2007-11"], panel.loc["2008"]
    fold = _Fold(panel, train.index.unique("date"), test.index.unique("date"))
    expected = _reference(clone(pipe).set_params(est__n_jobs=1), train, test)
    pd.testing.assert_series_equal(fold.predict(pipe), expected, check_exact=True)
    assert pipe[-1].n_jobs == 2 and not hasattr(pipe[-1], "estimators_")


def test_combinatorial_portfolios_match_separate_fits(panel):
    pipe = model_zoo()["ridge"]
    # Deux blocs d’un an, un seul écarté, sans embargo pour cette vérification.
    calculated = cpcv_performance(panel, {"ridge": pipe}, n_groups=2, k_test=1, embargo_months=0)
    for block, (held, other) in enumerate([("2008", "2009"), ("2009", "2008")]):
        train, test = panel.loc[other], panel.loc[held]
        predictions = _reference(pipe, train, test)
        net = long_short_returns(predictions.unstack(), test.target.unstack())["net"]
        assert calculated.loc["ridge", block] == pytest.approx(sharpe_monthly(net), abs=1e-14)
