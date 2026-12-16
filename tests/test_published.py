"""Contrôles hors ligne des résultats chronologiques, depuis les seules séries publiées."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from memoire2.portfolio import long_short_returns

RESULTS = Path(__file__).resolve().parents[1] / "results"
MONTHS = pd.date_range("2008-01-01", "2024-04-01", freq="MS")
MODELS = {"ridge", "elastic_net", "random_forest", "extra_trees", "hist_gb", "mlp", "rff_ridge", "ensemble"}
EQUAL, MOMENTUM = "equipondere_long_only", "controle_momentum_vol"
FEE = 0.001
FIELDS = ["gross", "net", "turnover", "n_long", "n_short"]


@pytest.fixture(scope="module", params=["canada", "usa"])
def country(request):
    return request.param


@pytest.fixture(scope="module")
def forecasts(country):
    frames = {
        "macro": pd.read_parquet(RESULTS / f"predictions_{country}.parquet"),
        "prix": pd.read_parquet(RESULTS / f"predictions_prix_{country}.parquet"),
    }
    for panel in frames.values():
        assert set(panel) == MODELS | {"target"}
        assert panel.index.is_unique and np.isfinite(panel.to_numpy()).all()
        target = panel["target"].unstack("ticker")
        assert target.index.equals(MONTHS) and target.shape[1] == 50 and (target > -1).all().all()
    pd.testing.assert_series_equal(frames["macro"].target, frames["prix"].target, check_exact=True)
    return frames


@pytest.fixture(scope="module")
def monthly(country):
    data = pd.read_csv(RESULTS / "tables" / f"mensuel_{country}.csv", parse_dates=["date"])
    groups = {(v, m): df.set_index("date")[FIELDS] for (v, m), df in data.groupby(["variables", "model"])}
    expected = {(v, m) for v in ("prix", "macro") for m in MODELS} | {("reference", EQUAL), ("reference", MOMENTUM)}
    assert set(groups) == expected and len(data) == len(expected) * len(MONTHS)
    for frame in groups.values():
        assert frame.index.equals(MONTHS) and np.isfinite(frame.to_numpy()).all()
        np.testing.assert_allclose(frame.net, frame.gross - FEE * frame.turnover, atol=1e-14, rtol=0)
    return groups


def test_calendars_cover_the_same_months_with_contiguous_holding_periods(country):
    cal = pd.read_csv(RESULTS / "tables" / f"calendrier_{country}.csv", parse_dates=["date", "achat", "fin"])
    assert pd.DatetimeIndex(cal.date).equals(MONTHS)
    assert (cal.achat.dt.to_period("M") == cal.date.dt.to_period("M")).all()
    assert (cal.achat.dt.weekday < 5).all()
    assert cal.achat.iloc[0] == pd.Timestamp("2008-01-02") and cal.fin.iloc[-1] == pd.Timestamp("2024-05-01")
    np.testing.assert_array_equal(cal.fin.iloc[:-1], cal.achat.iloc[1:])


def _weights(scores):
    """Répartit les dix places de chaque côté en comptant les titres strictement mieux classés."""
    x = scores.to_numpy()
    rivals = x[:, None, :]
    own = x[:, :, None]
    tied = (rivals == own).sum(axis=2)
    purchases = np.clip((10 - (rivals > own).sum(axis=2)) / tied, 0, 1)
    sales = np.clip((10 - (rivals < own).sum(axis=2)) / tied, 0, 1)
    return (purchases - sales) / 10


def _account(weights, realized):
    """Repart de 100 dollars et suit séparément les liquidités et le montant signé par action."""
    cash = 100.0
    holdings = np.zeros(50)
    rows = []
    for w, r in zip(weights, realized.to_numpy(), strict=True):
        capital = cash + holdings.sum()
        trades = capital * w - holdings
        exchanged = np.abs(trades).sum()
        cash -= trades.sum() + FEE * exchanged
        holdings = capital * w * (1 + r)
        net = (cash + holdings.sum()) / capital - 1
        rows.append([w @ r, net, exchanged / capital, (w > 0).sum(), (w < 0).sum()])
    return np.array(rows)


def test_both_references_from_returns_and_momentum_scores(country, forecasts, monthly):
    realized = forecasts["macro"].target.unstack()
    scores = pd.read_csv(
        RESULTS / "tables" / f"momentum_{country}.csv",
        parse_dates=["date"],
        index_col="date",
        float_precision="round_trip",
    )
    assert scores.index.equals(MONTHS) and set(scores) == set(realized)
    assert np.isfinite(scores.to_numpy()).all()
    weights = {EQUAL: np.full(realized.shape, 1 / 50), MOMENTUM: _weights(scores[realized.columns])}
    for model, w in weights.items():
        np.testing.assert_allclose(
            monthly["reference", model], _account(w, realized), atol=1e-12, rtol=0, err_msg=model
        )


def test_portfolios_from_predictions_are_independent_of_column_order(forecasts, monthly):
    realized = forecasts["macro"].target.unstack()
    for group, panel in forecasts.items():
        for model in sorted(MODELS):
            scores = panel[model].unstack().loc[:, realized.columns]
            expected = _account(_weights(scores), realized)
            np.testing.assert_allclose(monthly[group, model], expected, atol=1e-12, rtol=0, err_msg=f"{group} {model}")
            if group == "macro":
                original = long_short_returns(scores, realized)
                reversed_order = long_short_returns(scores.iloc[:, ::-1], realized)
                pd.testing.assert_frame_equal(original, reversed_order, check_exact=True)
                np.testing.assert_allclose(original[FIELDS], expected, atol=1e-12, rtol=0, err_msg=model)


def test_annualized_returns_compound_all_months(country, monthly):
    summary = pd.read_csv(RESULTS / "tables" / f"walk_forward_{country}.csv", index_col="model")
    comparison = pd.read_csv(RESULTS / "tables" / f"comparaison_macro_{country}.csv", index_col="model")
    assert summary.index.is_unique and set(summary.index) == MODELS | {EQUAL, MOMENTUM}
    assert comparison.index.is_unique and set(comparison.index) == MODELS
    for (group, model), frame in monthly.items():
        rates = np.expm1(12 * np.log1p(frame[["gross", "net"]]).mean())
        if group != "prix":
            row = summary.loc[model]
            assert row.mois_total == len(MONTHS)
            assert row.mois_actifs == (frame.n_long > 0).sum()
            assert row.cagr_brut == pytest.approx(rates.gross, abs=1e-12)
            assert row.cagr_net == pytest.approx(rates.net, abs=1e-12)
        if group != "reference":
            assert comparison.loc[model, f"cagr_{group}"] == pytest.approx(rates.net, abs=1e-12)
