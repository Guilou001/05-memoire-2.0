"""Relire les CSV au complet et recalculer indépendamment chaque observation américaine."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from memoire2.data import FRED_CODES_202406
from memoire2.vintages_us import load_historical, load_vintages

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TABLES = ROOT / "results" / "tables"


def independent_month(content, columns):
    """Utilise les dates des CSV et les rapports des niveaux plutôt que les positions des lignes."""
    frame = pd.read_csv(BytesIO(content), index_col=0, usecols=["sasdate", *columns], float_precision="round_trip")
    frame = frame.iloc[1:].copy()
    frame.index = pd.to_datetime(frame.index, format="%m/%d/%Y").to_period("M")
    for name, level in frame.items():
        match FRED_CODES_202406[name]:
            case 2:
                frame[name] = level.diff()
            case 4:
                frame[name] = np.log(level)
            case 5:
                frame[name] = np.log(level / level.shift(1))
            case 6:
                frame[name] = np.log(level * level.shift(2) / level.shift(1) ** 2)
            case _:
                raise ValueError(f"Code inattendu pour {name}.")
    return frame


def verify(raw_dir: Path, tables: Path) -> tuple[int, float]:
    historical = load_historical(raw_dir, end="2026-06")
    panels, _ = load_vintages(raw_dir)
    pd.testing.assert_frame_equal(historical.loc[:"2024-04"], panels["historique"])
    calendar = pd.concat(
        pd.read_csv(tables / f"vintages_us_calendrier{suffix}.csv", index_col="date", parse_dates=True)
        for suffix in ("", "_suite")
    )
    columns = [name.removeprefix("m_") for name in historical.columns]
    folder = raw_dir / "vintages_us"
    deviations = []
    with ZipFile(folder / "1999.zip") as early, ZipFile(folder / "2015.zip") as recent:
        reference = independent_month(recent.read("FRED-MD_2024m06.csv"), columns)
        for date in historical.index:
            decision = date.to_period("M")
            vintage = str(decision - 2)
            if vintage.startswith("2026-"):
                content = (folder / f"{vintage}.csv").read_bytes()
            else:
                archive = recent if vintage >= "2015-01" else early
                endings = (vintage + ".csv", vintage.replace("-", "m") + ".csv")
                (filename,) = (p for p in archive.namelist() if p.endswith(endings))
                content = archive.read(filename)
            frame = independent_month(content, columns)
            for name in columns:
                actual = frame[name].last_valid_index()
                if actual != decision - 2 - calendar.at[date, name] or actual > decision - 3:
                    raise ValueError(f"Date incohérente pour {name} en {decision}.")
                col = f"m_{name}"
                deviations.append(abs(frame.at[actual, name] - historical.at[date, col]))
                if date in panels["revise"].index:
                    deviations.append(abs(reference.at[actual, name] - panels["revise_dates"].at[date, col]))
                    deviations.append(abs(reference.at[decision - 2, name] - panels["revise"].at[date, col]))
    if not np.isfinite(deviations).all() or max(deviations) > 1e-12:
        raise ValueError("Les deux méthodes de calcul divergent.")
    return len(deviations), max(deviations)


if __name__ == "__main__":
    count, maximum = verify(RAW, TABLES)
    print(f"{count} transformations comparées, écart maximal de {maximum:.3g}.")
