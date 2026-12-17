"""Contrôles du calendrier des secteurs et des changements de composition des fonds."""

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor

from memoire2.survie import delay_prices, delayed_forecast, direct_outcomes, read_sectors, sector_panel
from memoire2.survie_fonds import FUNDS, holdings, summarize

TABLES = Path(__file__).resolve().parents[1] / "results" / "tables"


def source(tmp_path, first="2.5"):
    header = "," + ",".join(f"S{i}" for i in range(49))
    path = tmp_path / "daily.zip"
    with zipfile.ZipFile(path, "w") as handle:
        lines = [
            "Average Value Weighted Returns -- Daily",
            header,
            "19991231" + ",-999" * 49,
            "20000103" + f",{first}" * 49,
            "20000104" + ",-10" * 49,
            "20000105" + ",-999" * 49,
            "",
            "Average Equal Weighted Returns -- Daily",
            header,
            "20000103" + ",1" * 49,
            "20000104" + ",10" * 49,
        ]
        handle.writestr("french.csv", "\r\n".join(lines))
    return path


def test_sector_compounding_and_cutoff(tmp_path):
    path = source(tmp_path)
    series = read_sectors(path, end="2000-01-04")
    assert series.shape == (2, 49)
    assert series.iloc[-1, 0] == pytest.approx(1.025 * 0.90)
    equal = read_sectors(path, end="2000-01-04", weighting="equal")
    assert equal.iloc[-1, 0] == pytest.approx(1.01 * 1.10)


@pytest.mark.parametrize("missing", ["-99.99", "-999", "", "inf"])
def test_sector_returns_never_imputed(tmp_path, missing):
    path = source(tmp_path, missing)
    with pytest.raises(ValueError, match="manquant"):
        read_sectors(path, end="2000-01-04")


def test_sector_holding_starts_after_the_decision():
    days = pd.bdate_range("2000-01-03", "2001-04-02")
    levels = pd.DataFrame({"up": np.linspace(10, 25, len(days)), "flat": 20.0}, index=days)
    base = sector_panel(levels)
    # Cours d'exécution modifiés, anticipation inchangée.
    levels.loc["2001-03-01", "up"] = 12
    levels.loc["2001-04-02", "up"] = 15
    current = sector_panel(levels)
    row = (pd.Timestamp("2001-03-01"), "up")
    assert current.loc[row, "target"] == pytest.approx(0.25)
    pd.testing.assert_series_equal(current.loc[row].drop("target"), base.loc[row].drop("target"))
    assert current.index.get_level_values("date").max() == row[0]


def test_holdings_ignore_cash_and_ambiguous_symbols(tmp_path):
    path = tmp_path / "survie_EWC_20071231.csv"
    path.write_text(
        FUNDS["EWC"][1] + '\nFund Holdings as of,"Dec 31, 2007"\n\n'
        'Ticker,Market Value,Asset Class\nA,"1,000.00",Equity\nB,400,Equity\n'
        "C,200,Equity\nC,300,Equity\n-,100,Equity\nD,500,Cash\n"
    )
    old = holdings("EWC", "20071231", root=tmp_path)
    record = summarize("EWC", "20071231", old, pd.DataFrame({"Ticker": ["A"]}))
    assert record["lignes_actions"] == 5
    assert record["symboles_ambigus"] == 3
    assert record["symboles_absents"] == 1
    assert record["poids_absents"] == pytest.approx(0.20)
    assert record["poids_ambigus"] == pytest.approx(0.30)
    path.write_text(path.read_text().replace("2007", "2024"))
    with pytest.raises(ValueError, match="date"):
        holdings("EWC", "20071231", root=tmp_path)


def test_monthly_high_uses_the_precision_of_the_daily_file():
    days = pd.bdate_range("2000-01-03", "2001-04-02")
    levels = pd.DataFrame({"A": 100.0, "B": 106.0, "C": 10.0}, index=days)
    # Deux hausses de 7,29 % encore égales à la précision du fichier.
    levels.loc["2001-02-15":, "A"] *= 1.0729
    levels.loc["2001-02-15":, "B"] *= 1.0728999999999997
    ranks = sector_panel(levels).loc["2001-03-01", "maxret_1m"]
    assert ranks["A"] == ranks["B"] == 0.25


def test_direct_compounding_excludes_first_session_and_includes_exit():
    values = pd.DataFrame(
        {"A": [0.9, -0.1, 0.2, -0.5, 0.1]},
        index=pd.to_datetime(["2001-01-02", "2001-01-31", "2001-02-01", "2001-02-28", "2001-03-01"]),
    )
    np.testing.assert_allclose(direct_outcomes(values)["A"], [0.08, -0.45])


def test_delay_applies_to_features_and_to_the_last_target_in_training():
    dates = pd.date_range("2005-01-01", "2008-01-01", freq="MS", name="date")
    index = pd.MultiIndex.from_product([dates, ["A", "B"]], names=["date", "ticker"])
    # La cible de septembre 2007 finit en octobre, trop tard pour une décision
    # de janvier 2008 fondée sur les données disponibles fin septembre 2007.
    panel = pd.DataFrame({"mom_1": index.get_level_values("date").month, "target": 0.0}, index=index)
    panel.loc[(slice("2007-09-01", None), slice(None)), "target"] = 2.0
    panel.loc[("2007-08-01", "A"), "target"] = 58.0
    delayed = delay_prices(panel)
    assert delayed.index.min()[0] == pd.Timestamp("2005-04-01")
    assert delayed.loc[("2008-01-01", "A"), "mom_1"] == 10
    # Avril 2005 à août 2007 inclus, soit 29 mois et deux titres.
    forecasts = delayed_forecast(DummyRegressor(strategy="mean"), delayed)
    np.testing.assert_array_equal(forecasts.to_numpy(), [[1.0, 1.0]])


@pytest.mark.parametrize(("suffix", "count"), [("", 12), ("_delai", 3), ("_direct", 3)])
def test_published_sector_statistics_from_months(suffix, count):
    rows = pd.read_csv(TABLES / f"survie_mensuel{suffix}.csv", parse_dates=["date"])
    columns = ["ponderation", "graine", "variables"]
    stats = pd.read_csv(TABLES / f"survie_secteurs{suffix}.csv").set_index(columns)
    assert len(stats) == len(rows.groupby(columns)) == count
    for ids, values in rows.groupby(columns):
        line = stats.loc[ids]
        assert pd.DatetimeIndex(values.date).equals(pd.date_range("2008-01-01", "2024-04-01", freq="MS"))
        assert (values.n_long == 10).all() and (values.n_short == 10).all()
        assert values.turnover.iloc[0] == pytest.approx(2)
        monthly = values.gross - values.turnover / 1000
        np.testing.assert_allclose(monthly, values.net, atol=1e-13)
        assert np.expm1(np.log1p(monthly).mean() * 12) == pytest.approx(line.cagr_net)
        assert 1 - values.eqm.sum() / values.moyenne_carres.sum() == pytest.approx(line.r2)
        assert values.spearman.mean() == pytest.approx(line.spearman)


def test_hac_statistics_are_monthly_and_paired():
    stats = pd.read_csv(TABLES / "survie_secteurs.csv").set_index(["ponderation", "graine", "variables"])
    data = pd.read_csv(TABLES / "survie_mensuel.csv")

    def hac(values):
        # Six autocovariances au noyau de Bartlett, sans diviseur de petit échantillon.
        n = len(values)
        residuals = values - values.mean()
        variance = sum(term * term for term in residuals)
        for lag in range(1, 7):
            overlap = sum(residuals[i] * residuals[i - lag] for i in range(lag, n))
            variance += 2 * (1 - lag / 7) * overlap
        return sum(values) / np.sqrt(variance)

    for (weight, seed), group in data.groupby(["ponderation", "graine"]):
        grouped = group.pivot(index="date", columns="variables", values=["eqm", "net"])
        for variant in ("historique", "revise_dates"):
            row = stats.loc[(weight, seed, variant)]
            gain = (grouped.eqm.prix - grouped.eqm[variant]).to_numpy()
            delta = (grouped.net[variant] - grouped.net.prix).to_numpy()
            assert row.t_reduction_erreur == pytest.approx(hac(gain), abs=1e-10)
            assert row.t_ecart_net == pytest.approx(hac(delta), abs=1e-10)
