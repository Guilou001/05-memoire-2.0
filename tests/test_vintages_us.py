"""Contrôles des millésimes FRED-MD sans connexion à la Fed."""

import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from memoire2 import vintages_us as vintages

OUT = Path(__file__).resolve().parents[1] / "results" / "tables"


def _sample(end="2024-01", *, revised=False):
    """Les niveaux changent avec le mois et avec le millésime."""
    columns = sorted(vintages.COLUMNS)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["sasdate", *columns])
    writer.writerow(["Transform:", *(vintages.TRANSFORMS[k] for k in columns)])
    for i, date in enumerate(pd.period_range("2023-10", end, freq="M")):
        row = {k: 50 + i for k in columns}
        row["UNRATE"] = 3 + i**2
        row["CPIAUCSL"] = 2 ** (i**2)
        row["PAYEMS"] = 100 + i
        row["HOUST"] = 400 + i if revised else 100 + i
        if not revised and i == 3:
            row["HOUST"] = ""
        writer.writerow([date.strftime("%m/01/%Y"), *(row[k] for k in columns)])
    return buf.getvalue().encode()


def test_date_transformations_and_fallback():
    row = vintages.historical_row(_sample(), pd.Period("2024-02", "M"))
    assert row.index.tolist() == [pd.Timestamp("2024-04-01")]
    assert row.index.name == "date"
    assert row.iloc[0].m_UNRATE == 5.0
    assert row.iloc[0].m_CPIAUCSL == pytest.approx(2 * np.log(2))
    assert row.iloc[0].m_PAYEMS == pytest.approx(np.log(103 / 102))
    assert row.iloc[0].m_HOUST == pytest.approx(np.log(102))


@pytest.mark.parametrize("period", ["2024-01", "2024-03"])
def test_refuse_mislabeled_month(period):
    with pytest.raises(ValueError, match="calendrier"):
        vintages.historical_row(_sample(), pd.Period(period, freq="M"))


def test_refuse_changed_transform_and_missing_history():
    with pytest.raises(ValueError, match="transformation modifiée"):
        vintages.historical_row(_sample().replace(b"Transform:,", b"Transform:,9", 1), pd.Period("2024-02", "M"))
    with pytest.raises(ValueError, match="Aucune transformation"):
        vintages._last_observed(np.array([[1, np.nan], [2, np.nan]]))


def test_later_revisions_must_not_move_historical_data(tmp_path, monkeypatch):
    directory = tmp_path / "vintages_us"
    directory.mkdir()
    archive = directory / "mock.zip"

    def mock(reference: bytes):
        with ZipFile(archive, "w") as z:
            z.writestr("folder/2024-02.csv", _sample())
            z.writestr("FRED-MD-2024m03.csv", _sample("2024-02"))
            z.writestr("FRED-MD_2024m06.csv", reference)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        monkeypatch.setattr(vintages, "ARCHIVES", {"mock.zip": ("test", digest)})

    mock(_sample("2024-05", revised=True))
    frames, calendar = vintages.load_vintages(tmp_path, "2024-04", "2024-04")
    # En avril, le fichier de février inclut janvier sauf HOUST limité à décembre.
    assert calendar.iloc[0].millesime == "2024-02"
    assert calendar.iloc[0].HOUST == 2 and calendar.iloc[0].UNRATE == 1
    assert frames["historique"].iloc[0].m_HOUST == pytest.approx(np.log(102))
    assert frames["revise_dates"].iloc[0].m_HOUST == pytest.approx(np.log(402))
    assert frames["revise"].iloc[0].m_HOUST == pytest.approx(np.log(404))
    assert frames["revise_dates"].iloc[0].m_UNRATE == 5
    assert frames["revise"].iloc[0].m_UNRATE == 7
    mock(b"un millesime futur illisible")
    untouched = vintages.load_historical(tmp_path, "2024-04", "2024-04")
    pd.testing.assert_frame_equal(untouched, frames["historique"])
    archive.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="SHA-256"):
        vintages.load_historical(tmp_path, "2024-04", "2024-04")


def test_published_vintages_precede_decisions():
    months = pd.concat(
        pd.read_csv(OUT / f"vintages_us_calendrier{suffix}.csv", index_col="date", parse_dates=True)
        for suffix in ("", "_suite")
    )
    assert months.index.equals(pd.date_range("2001-02", "2026-06", freq="MS"))
    assert (months.millesime == (months.index.to_period("M") - 2).astype(str)).all()
    assert months[list(vintages.COLUMNS)].ge(1).all().all()


def test_published_comparison_r2_and_costs():
    monthly = pd.read_csv(OUT / "vintages_us_mensuel.csv", parse_dates=["date"])
    summary = pd.read_csv(OUT / "vintages_us.csv").set_index(["seed", "variante"])
    assert len(monthly) == 196 * 4 * 2
    assert set(summary.index) == {
        (seed, v) for seed in (123, 124) for v in ("historique", "revise_dates", "revise", "prix")
    }
    targets = pd.read_parquet(OUT.parent / "predictions_usa.parquet").target.unstack("ticker")
    for key, rows in monthly.groupby(["seed", "variante"]):
        record = summary.loc[key]
        assert pd.DatetimeIndex(rows.date).equals(targets.index)
        np.testing.assert_allclose(rows.r2_denom, (targets**2).mean(axis=1), atol=1e-14, rtol=0)
        np.testing.assert_allclose(rows.net, rows.gross - 0.001 * rows.turnover, atol=1e-14, rtol=0)
        assert record.r2 == pytest.approx(1 - rows.mse.sum() * 50 / (targets**2).sum().sum(), abs=1e-12)
        assert record.cagr_net == pytest.approx(np.expm1(12 * np.log1p(rows.net).mean()), abs=1e-12)


def test_paired_newey_west_matches_direct_bartlett_sum():
    """Vérifie les écarts appariés sur les 196 mois plutôt que sur 9 800 actions."""
    monthly = pd.read_csv(OUT / "vintages_us_mensuel.csv")
    summary = pd.read_csv(OUT / "vintages_us.csv").set_index(["seed", "variante"])
    for seed, rows in monthly.groupby("seed"):
        for value, direction, metric in [("mse", -1, "t_gain_precision"), ("net", 1, "t_ecart_net")]:
            wide = rows.pivot(index="date", columns="variante", values=value)
            for label in ("prix", "revise_dates", "revise"):
                x = direction * (wide[label] - wide.historique).to_numpy()
                residuals = x - x.mean()
                variance = residuals @ residuals
                for lag in range(1, 7):
                    variance += 2 * (1 - lag / 7) * (residuals[lag:] @ residuals[:-lag])
                observed = summary.loc[(seed, label), metric]
                assert observed == pytest.approx(x.sum() / np.sqrt(variance), abs=1e-10)
