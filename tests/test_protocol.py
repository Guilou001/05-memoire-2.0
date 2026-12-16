"""Contre-exemples datés et contrôles indépendants des diagnostics de sélection."""

import json
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from memoire2 import metrics as mx
from memoire2.models import MacroFactorDesign
from memoire2.runner import RESULTS
from memoire2.validation import completed_months, purge_train_dates, walk_forward_splits


def test_training_excludes_label_that_settles_on_execution_day():
    dates = pd.date_range("2001-02-01", "2009-12-01", freq="MS")
    assert completed_months(dates, "2004-01-01").max() == pd.Timestamp("2003-11-01")
    assert completed_months(dates, "2008-01-01").max() == pd.Timestamp("2007-11-01")
    splits = walk_forward_splits(dates, "2008-01-01")
    assert [(tr.max().strftime("%Y-%m"), te.min().strftime("%Y-%m")) for tr, te in splits] == [
        ("2007-11", "2008-01"),
        ("2008-11", "2009-01"),
    ]
    # Treize mois calendaires, indépendamment du nombre de jours dans février.
    purged = purge_train_dates(dates, pd.to_datetime(["2008-01-01"]), 13)
    assert pd.Timestamp("2009-02-01") not in purged and pd.Timestamp("2009-03-01") in purged


def test_design_is_fit_only_on_past_and_accepts_prices_alone():
    dates = pd.date_range("2003-01-01", periods=4, freq="MS")
    idx = pd.MultiIndex.from_product([dates, ["A", "B"]], names=["date", "ticker"])
    x = pd.DataFrame({"mom_1": [0.5, -0.5] * 4, "m_a": np.repeat([2, 0, 4, 1e9], 2)}, index=idx)
    design = MacroFactorDesign(n_factors=1).fit(x.iloc[:6])
    assert design.scaler_.mean_.item() == pytest.approx(2)
    assert design.scaler_.n_samples_seen_ == 3
    first = design.transform(x.iloc[:6])
    np.testing.assert_allclose(first, design.transform(x)[:6])
    raw = x[["mom_1"]]
    np.testing.assert_allclose(MacroFactorDesign().fit_transform(raw), raw)


def test_drawdown_includes_first_loss_and_cash_is_not_a_zero_sharpe():
    assert mx.max_drawdown(pd.Series([-0.20, -0.10, 0.50])) == pytest.approx(-0.28)
    assert np.isnan(mx.sharpe_monthly(pd.Series([0.0] * 20)))
    assert np.isnan(mx.r2_oos_gkx(np.zeros(3), np.ones(3)))
    with pytest.raises(ValueError):
        mx.r2_oos_gkx(np.ones((3, 1)), np.ones(3))


def test_selection_is_invariant_to_order_and_excludes_inactive_halves():
    dates = pd.date_range("2000-01-01", periods=16, freq="MS")
    returns = pd.DataFrame(
        {"A": [0.01, 0.02] * 8, "B": [-0.01, 0.01] * 8, "C": [0.0] * 8 + [0.01, -0.01] * 4}, index=dates
    )
    assert mx.comparable_candidates(returns) == ["A", "B"]
    ab = returns[["A", "B"]]
    selected = mx.selection_partitions(ab)
    assert len(selected) == 70 and selected.blocks.nunique() == 70
    assert (selected.below_median == 0).all()
    pd.testing.assert_frame_equal(selected, mx.selection_partitions(ab.iloc[:, ::-1]))


@pytest.mark.parametrize("country", ["canada", "usa"])
def test_constant_forecast_control_and_symmetric_selection_from_monthly_returns(country):
    forecasts = pd.read_parquet(RESULTS / f"predictions_{country}.parquet")
    directory = RESULTS / "tables"
    controls = pd.read_csv(directory / "placebo.csv").query("country == @country and variables == 'macro'")
    target = forecasts.target.to_numpy().reshape(-1, 50)
    for row in controls.itertuples():
        common = forecasts[row.model].to_numpy().reshape(-1, 50).mean(axis=1, keepdims=True)
        expected = 1 - np.linalg.norm(target - common) ** 2 / np.linalg.norm(target) ** 2
        assert row.r2_commun == pytest.approx(expected, abs=1e-12)

    monthly = pd.read_csv(directory / f"mensuel_{country}.csv")
    returns = monthly.query("variables == 'macro'").pivot(index="date", columns="model", values="net")
    summary = json.loads((directory / f"pbo_{country}.json").read_text())
    assert summary["exclus"] == ["elastic_net"]
    active = returns.drop(columns=summary["exclus"]).to_numpy()
    # Les 196 dates forment alternativement des blocs de 25 et 24 observations.
    group = np.repeat(np.arange(8), [25, 24] * 4)
    losses = 0
    for subset in combinations(range(8), 4):
        mask = np.isin(group, subset)
        left, right = active[mask], active[~mask]
        best = np.argmax(left.mean(axis=0) / left.std(axis=0))
        score = right.mean(axis=0) / right.std(axis=0)
        losses += int(score[best] < np.median(score))
    assert losses / 70 == pytest.approx(summary["pbo"])
