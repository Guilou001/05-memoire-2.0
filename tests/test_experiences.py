"""Contrôles hors ligne sur données artificielles et sur les tableaux publiés."""

import hashlib
import json
import shutil

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from PIL import Image

from memoire2.experience import shared_positions
from memoire2.frais import compile_kernel, fee_sweep
from memoire2.hors_periode import (
    SPEC_HASH,
    evaluate,
    months,
    outcomes,
    paired_interval,
    protocol,
    read_records,
    signals,
    validate_date,
)
from memoire2.runner import RESULTS, ROOT
from memoire2.vintages_ca import compare_releases, materialize

TABLES = RESULTS / "tables"
SPEC = protocol(ROOT / "docs/protocole.json")


def test_publication_day_strictly_before_formation_and_constant_reference_month():
    idx = pd.MultiIndex.from_tuples(
        [
            (pd.Timestamp(day), pd.Timestamp(ref))
            for day, ref in [
                ("2024-02-29", "2023-12"),
                ("2024-03-01", "2024-01"),
                ("2024-06-28", "2023-12"),
                ("2024-06-28", "2024-01"),
                ("2024-07-01", "2024-01"),
            ]
        ],
        names=["release", "period"],
    )
    v = pd.DataFrame({"x": [1, 2, 3, 4, 999]}, index=idx)
    data, cal = compare_releases(v, pd.date_range("2024-03", periods=1, freq="MS"))
    assert [x.iloc[0, 0] for x in data.values()] == [1, 3, 4]
    assert cal.iloc[0].retard == 1
    with pytest.raises(ValueError):
        compare_releases(v, pd.date_range("2000-01", periods=1, freq="MS"))


def test_gdp_change_uses_two_months_from_one_release():
    rows = []
    for edition, series in [("March 31, 2023", [100, 101]), ("April 28, 2023", [200, 206])]:
        for i, x in enumerate(series):
            rows.extend((edition, f"2023-0{i + 1}", k, x) for k in "abc")
    f = pd.DataFrame(rows, columns=["Release", "REF_DATE", "branch", "VALUE"])
    result = materialize(f, "branch", growth=True)
    np.testing.assert_allclose(result.m_a, np.log([1.01, 1.03]) * 100)


def test_signals_do_not_use_post_cutoff_prices():
    dates = pd.date_range("2020-02", periods=3, freq="MS", name="date")
    prices = pd.DataFrame(
        np.exp(np.random.default_rng(13).normal(0, 0.02, (620, 4)).cumsum(0)),
        index=pd.bdate_range("2018-01-01", periods=620),
    )
    spec = SPEC | {"n_sectors": 4}
    reference = signals(prices, dates, spec)
    prices.loc["2020-01":] = 400
    pd.testing.assert_frame_equal(reference, signals(prices, dates, spec))
    month = prices.resample("ME").last()
    actual = month.loc["2019-10-31"] / month.loc["2019-09-30"] - 1
    np.testing.assert_allclose(reference.loc[dates[0], "mom_1"], (actual.rank() - 1) / 3 - 0.5)


def test_return_starts_and_ends_on_first_closes():
    p = pd.DataFrame(
        {"a": [8, 10, 55, 15, 200]},
        index=pd.to_datetime(["2024-06-28", "2024-07-01", "2024-07-31", "2024-08-01", "2024-08-02"]),
    )
    assert outcomes(p, pd.DatetimeIndex(["2024-07-01"])).iloc[0, 0] == 0.5
    with pytest.raises(ValueError):
        outcomes(p, pd.DatetimeIndex(["2024-08-01"]))


def test_protocol_and_timestamp(tmp_path):
    assert len(months(SPEC, "historical")) == 24 and len(months(SPEC, "prospective")) == 36
    fake = tmp_path / "modified.json"
    fake.write_text(json.dumps(SPEC | {"seed": 888}))
    with pytest.raises(ValueError):
        protocol(fake)
    first = pd.Timestamp("2027-01-01")
    validate_date(first, pd.Timestamp("2026-12-31"), SPEC)
    with pytest.raises(ValueError):
        validate_date(first, first, SPEC)
    with pytest.raises(FileNotFoundError):
        read_records(tmp_path, SPEC)
    initial = (RESULTS / "prospectif/2027-01.json").read_bytes()
    # Empreinte de la première prévision publiée, avant janvier 2027 (commit 35645ac).
    assert hashlib.sha256(initial).hexdigest() == "89faeb4da434bc2e4f5eb538644b039329d4d38d23bbae7d64bac6b7a4971936"
    record = json.loads(initial)
    assert record["protocole"] == SPEC_HASH
    assert record["derniere_seance"] == "2026-09-30" and record["millesime"] == "2026-11"
    assert all(len(v) == 49 for v in record["previsions"].values())
    sample = SPEC | {"prospective": ["2027-01", "2027-01"]}
    first_pred = read_records(RESULTS / "prospectif", sample)
    assert first_pred["prix"].columns.equals(first_pred["historique"].columns)


def test_excludes_missing_month_or_sector():
    dates = months(SPEC, "historical")
    y = pd.DataFrame(1.0, index=dates, columns=range(49))
    with pytest.raises(ValueError):
        evaluate({}, y.iloc[1:], SPEC, "historical")
    with pytest.raises(ValueError):
        evaluate({"prix": y.iloc[:, :48]}, y, SPEC, "historical")


def _hac(x, lags):
    model = sm.OLS(x.to_numpy(), np.ones((len(x), 1))).fit(
        cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": False}
    )
    return model.bse[0]


def test_paired_hac_and_sector_returns():
    df = pd.read_csv(TABLES / "hors_periode_mensuel.csv", index_col="date", parse_dates=True)
    assert df.index.equals(months(SPEC, "historical"))
    delta = df.mse_prix - df.mse_historique
    stat = pd.read_csv(TABLES / "hors_periode_intervalle.csv").iloc[0]
    se = _hac(delta, 3)
    assert paired_interval(delta, SPEC)["se"] == pytest.approx(se)
    np.testing.assert_allclose(
        [stat.gain_mse, stat.borne_inf, stat.borne_sup],
        [delta.mean(), delta.mean() - 1.96 * se, delta.mean() + 1.96 * se],
    )
    assert stat.mois_gain == (delta > 0).sum()
    summary = pd.read_csv(TABLES / "hors_periode.csv").set_index("variante")
    for k in summary.index:
        net = df["gross_" + k] - 0.001 * df["turnover_" + k]
        np.testing.assert_allclose(net, df["net_" + k], atol=1e-14)
        assert np.exp(np.log1p(net).mean() * 12) - 1 == pytest.approx(summary.at[k, "cagr_net"])
        assert 1 - df["mse_" + k].sum() / df.denominateur.sum() == pytest.approx(summary.at[k, "r2"])


def test_canadian_seeds_dont_inflate_observations():
    data = pd.read_csv(TABLES / "vintages_ca_mensuel.csv")
    assert len(data) == 20 * 52 * 4
    intervals = pd.read_csv(TABLES / "vintages_ca_intervalles.csv")
    for row in intervals.itertuples():
        p = data.groupby(["date", "variante"])[row.mesure].mean().unstack()
        diff = (p.historique - p[row.contre]) * (1 if row.mesure == "net" else -1)
        assert len(diff) == 52 and row.se == pytest.approx(_hac(diff, 6))
        assert row.gain == pytest.approx(diff.mean())
    c = pd.read_csv(TABLES / "vintages_ca_calendrier.csv")
    for k in ("ipc", "pib"):
        assert (c[k + "_publication"] < c.date).all() and (c[k + "_observation"] < c[k + "_publication"]).all()


@pytest.mark.parametrize("native", [False, True])
def test_costs_follow_dollars_and_include_the_first_order(native, tmp_path):
    if native and not shutil.which("c++"):
        pytest.skip("Pas de compilateur C++ local.")
    kernel = compile_kernel(ROOT / "native/frais.cpp", tmp_path) if native else None
    weights = np.array([[1.0, -1.0], [1.0, -1.0], [0.0, 0.0]])
    realized = np.array([[0.1, 0.03], [0.07, 0.02], [0.01, 0.02]])
    rates = np.array([0, 0.0001, 0.001, 0.01])
    calc = fee_sweep(weights, realized, rates, kernel)
    for j, fee in enumerate(rates):
        held = np.zeros(2)
        cash = 100.0
        for i, w in enumerate(weights):
            capital = cash + held.sum()
            trade = capital * w - held
            cash -= trade.sum() + np.abs(trade).sum() * fee
            held = (held + trade) * (1 + realized[i])
            assert (cash + held.sum()) / capital - 1 == pytest.approx(calc[i, j], abs=1e-14)
    with pytest.raises(ValueError):
        fee_sweep(weights, realized, [-0.001], kernel)
    with pytest.raises(ValueError):
        fee_sweep(weights, realized, [0.9], kernel)


def test_all_rates_match_existing_strategies_at_reference_cost():
    sweep = pd.read_csv(TABLES / "frais.csv")
    assert len(sweep) == 32 * 41 and not sweep.duplicated(["pays", "modele", "variables", "frais"]).any()
    for country in ("canada", "usa"):
        pub = pd.read_csv(TABLES / f"comparaison_macro_{country}.csv", index_col=0)
        baseline = sweep[(sweep.pays == country) & (sweep.frais == 0.001)]
        for row in baseline.itertuples():
            assert pub.at[row.modele, "cagr_" + row.variables] == pytest.approx(row.cagr, abs=1e-12)


def test_white_opaque_figures():
    images = list((RESULTS / "figures").glob("*.png"))
    assert len(images) >= 14
    for f in images:
        with Image.open(f) as im:
            assert im.convert("RGBA").getchannel("A").getextrema() == (255, 255), f
            for x in (0, im.width - 1):
                for y in (0, im.height - 1):
                    assert im.getpixel((x, y))[:3] == (255, 255, 255), f


def test_holm_adjustment_of_14_two_sided_probabilities():
    import math

    df = pd.read_csv(TABLES / "comparaisons.csv").sort_values("p_bilaterale")
    assert len(df) == 14 and not df.duplicated(["pays", "modele"]).any()
    raw = [math.erfc(abs(t) / np.sqrt(2)) for t in df.statistique]
    np.testing.assert_allclose(df.p_bilaterale, raw)
    adjusted = np.minimum(1, np.maximum.accumulate(np.arange(14, 0, -1) * raw))
    np.testing.assert_allclose(df.p_holm, adjusted)


def test_seed_statistics_against_monthly_files():
    rows = pd.read_csv(TABLES / "vintages_ca.csv").set_index(["seed", "variante"])
    for key, values in pd.read_csv(TABLES / "vintages_ca_mensuel.csv").groupby(["seed", "variante"]):
        np.testing.assert_allclose(values.net, values.gross - 0.001 * values.turnover, atol=1e-14)
        assert rows.loc[key, "cagr_net"] == pytest.approx((1 + values.net).prod() ** (12 / 52) - 1)
        assert rows.loc[key, "r2"] == pytest.approx(1 - values.mse.sum() / values.r2_denom.sum())


def test_same_securities_before_and_after_revisions():
    scores = pd.DataFrame([np.arange(50, dtype=float)])
    changed = scores.copy()
    changed.iloc[0, [0, 49]] = [49, 0]
    np.testing.assert_allclose(shared_positions(scores, changed), [[9, 9, 2]])
    tied = scores.copy()
    tied.iloc[0, 39] = 40
    np.testing.assert_allclose(shared_positions(scores, tied), [[9.5, 10, 0]])
    with pytest.raises(ValueError):
        shared_positions(scores, scores.iloc[:, ::-1])
    with pytest.raises(ValueError):
        shared_positions(scores.iloc[:, :20], scores.iloc[:, :20])


def test_future_records_must_be_complete_and_consistent(tmp_path):
    # Simulation de fichiers futurs à partir d’une copie temporaire des deux séries de janvier.
    record = json.loads((RESULTS / "prospectif/2027-01.json").read_bytes())
    for d in months(SPEC, "prospective"):
        record.update(
            creation_toronto=(d - pd.Timedelta(days=7)).isoformat(),
            decision=str(d.date()),
            millesime=str(d.to_period("M") - 2),
            derniere_seance=str((d.to_period("M") - 4).end_time.date()),
        )
        dest = tmp_path / f"{d:%Y-%m}.json"
        dest.write_text(json.dumps(record))
    assert read_records(tmp_path, SPEC)["prix"].shape == (36, 49)
    invalid = record | {"creation_toronto": record["decision"]}
    dest.write_text(json.dumps(invalid))
    with pytest.raises(ValueError, match="mois précédent"):
        read_records(tmp_path, SPEC)
    for key in ("sha256_fred", "sha256_french"):
        dest.write_text(json.dumps(record | {key: ""}))
        with pytest.raises(ValueError, match="Empreinte"):
            read_records(tmp_path, SPEC)
    record["previsions"]["historique"]["autre"] = record["previsions"]["historique"].pop("Aero")
    dest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="secteurs"):
        read_records(tmp_path, SPEC)


def test_paired_forecast_loss_from_archived_predictions():
    summary = pd.read_csv(TABLES / "comparaisons.csv")
    for country in ("canada", "usa"):
        stock = pd.read_parquet(RESULTS / f"predictions_prix_{country}.parquet")
        macro = pd.read_parquet(RESULTS / f"predictions_{country}.parquet")
        for row in summary[summary.pays == country].itertuples():
            losses = []
            for panel in (stock, macro):
                y = panel.target.unstack("ticker")
                error = panel[row.modele].unstack("ticker") - y
                assert error.shape == (196, 50) and not error.isna().any().any()
                losses.append((error * error).mean(axis=1))
            diff = losses[0] - losses[1]
            assert row.gain_mse == pytest.approx(diff.mean())
            assert row.statistique == pytest.approx(diff.mean() / _hac(diff, 6))
