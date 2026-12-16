"""Vérifications sur des prix et publications fictifs. Aucun téléchargement ni fichier privé."""

import numpy as np
import pandas as pd
import pytest

from memoire2.data import (
    BENCHMARKS,
    FILES,
    FRED_CODES_202406,
    execution_prices,
    prior_close_prices,
    read_macro,
    read_prices_daily,
    transform_fred,
)
from memoire2.panel import available_macro, build_panel, characteristics


def test_price_grids_distinguish_last_information_from_first_trade():
    dates = pd.to_datetime(["2019-12-31", "2020-01-02", "2020-01-31", "2020-02-03"])
    prices = pd.DataFrame({"A": [80.0, 100.0, 115.0, 105.0]}, index=dates)
    signal = prior_close_prices(prices)
    trades = execution_prices(prices)
    assert signal.loc["2020-01-01", "A"] == 80
    assert trades.loc["2020-01-01", "A"] == 100
    assert signal.loc["2020-02-01", "A"] == 115
    assert trades.loc["2020-02-01", "A"] == 105
    with pytest.raises(ValueError, match="mois entier"):
        execution_prices(prices.iloc[[0, 3]])


def test_sessions_follow_local_index_and_forbid_stale_execution(tmp_path):
    dates = pd.to_datetime(["2000-12-29", "2001-01-01", "2001-01-02"])
    prices = pd.DataFrame({"A": [80, 100, 105], "B": [40, np.nan, 45]}, index=dates)
    pd.Series([100, 103], index=dates[[0, 2]]).to_csv(tmp_path / BENCHMARKS["canada"])
    prices.to_csv(tmp_path / FILES["canada"])
    sessions = read_prices_daily("canada", tmp_path)
    assert sessions.index.tolist() == [dates[0], dates[2]]
    assert execution_prices(sessions).loc["2001-01-01", "A"] == 105
    prices.loc["2001-01-02", "B"] = np.nan
    prices.to_csv(tmp_path / FILES["canada"])
    with pytest.raises(ValueError, match="transaction manquant"):
        read_prices_daily("canada", tmp_path)


def test_fred_codes_match_hand_calculations():
    # x = 1, 2, 8. Dernières croissances 100 % puis 300 %, donc variation de 2.
    levels = pd.DataFrame({k: [1.0, 2.0, 8.0] for k in range(1, 8)})
    codes = pd.Series({k: k for k in range(7, 0, -1)})
    y = transform_fred(levels, codes)
    expected = [8.0, 6.0, 5.0, np.log(8), np.log(4), np.log(2), 2.0]
    np.testing.assert_allclose(y.iloc[-1], expected, rtol=1e-12)
    assert len(FRED_CODES_202406) == 126
    assert pd.Series(FRED_CODES_202406).value_counts().to_dict() == {1: 11, 2: 19, 4: 10, 5: 52, 6: 33, 7: 1}


def test_native_fred_file_uses_its_own_transform_row(tmp_path):
    (tmp_path / "Fred-MD.csv").write_text("sasdate,UNRATE,X\nTransform:,1,5\n1/1/2020,4,100\n2/1/2020,5,110\n")
    result = read_macro("usa", tmp_path).loc["2020-02-01"]
    assert result["UNRATE"] == 5
    assert result["X"] == pytest.approx(np.log(1.1))


def test_unknown_fred_series_without_code_is_not_assumed_stationary(tmp_path):
    (tmp_path / "Fred-MD.csv").write_text("sasdate;X\n1/1/2020;100\n2/1/2020;110\n")
    with pytest.raises(ValueError, match="transformation"):
        read_macro("usa", tmp_path)


def test_macro_columns_fixed_at_first_decision_and_imputed_from_the_past():
    dates = pd.date_range("2020-03-01", periods=5, freq="MS")
    macro = pd.DataFrame(
        {"stopped": [2, 4, np.nan, np.nan, 80], "late": [np.nan, 55, 66, 77, 88]},
        index=pd.date_range("2020-01-01", periods=5, freq="MS"),
    )
    actual = available_macro(macro, dates, lag=2)
    assert actual.columns.tolist() == ["stopped"]
    # Report de 4 pour un mois, puis moyenne des valeurs observées (2 + 4) / 2.
    assert actual["stopped"].tolist() == [2, 4, 4, 3, 80]
    pd.testing.assert_frame_equal(actual.iloc[:4], available_macro(macro.iloc[:4], dates[:4], lag=2))
    with pytest.raises(ValueError, match="mois de formation"):
        available_macro(macro, dates, lag=0)


def test_complete_panel_recovers_june_without_peeking_at_prices_or_publications(tmp_path):
    days = pd.bdate_range("2019-01-01", "2020-07-31")
    prices = pd.DataFrame({"A": np.linspace(50, 70, len(days)), "B": np.linspace(120, 110, len(days))}, index=days)
    prices.loc[["2020-05-29", "2020-06-01", "2020-06-30", "2020-07-01"], "A"] = [80, 100, 115, 105]
    prices.to_csv(tmp_path / FILES["usa"])
    prices["B"].to_csv(tmp_path / BENCHMARKS["usa"])
    (tmp_path / "Fred-MD.csv").write_text(
        "sasdate;COMPAPFFx;CP3Mx\n11/1/2019;0;0.3\n12/1/2019;0;0.4\n1/1/2020;0;0.5\n2/1/2020;0;0.6\n"
        "3/1/2020;0.7;1.35\n4/1/2020;;\n5/1/2020;0.12;0.17\n"
    )
    current = build_panel("usa", tmp_path)
    assert current.index.get_level_values("date").unique().tolist() == list(
        pd.date_range("2020-02-01", periods=5, freq="MS")
    )
    june = current.loc["2020-06-01"]
    assert june.loc["A", "target"] == pytest.approx(0.05)
    assert june.loc["A", "m_CP3Mx"] == 0.0
    assert june.loc["B", "m_COMPAPFFx"] == 0.7

    # La première clôture de juin modifie le rendement réalisé, jamais le signal d'achat de juin.
    changed = prices.copy()
    changed.loc["2020-06-01":, "A"] = 400.0
    changed.loc["2020-06-01", "A"] = 200.0
    new_features = characteristics(changed)
    for feature, before in characteristics(prices).items():
        pd.testing.assert_series_equal(before.loc["2020-06-01"], new_features[feature].loc["2020-06-01"])
    changed.to_csv(tmp_path / FILES["usa"])
    macro = tmp_path / "Fred-MD.csv"
    macro.write_text(macro.read_text().replace("0.12;0.17", "333;777"))
    modified = build_panel("usa", tmp_path).loc["2020-06-01"]
    pd.testing.assert_frame_equal(june.drop(columns="target"), modified.drop(columns="target"))
    assert modified.loc["A", "target"] == pytest.approx(1.0)
