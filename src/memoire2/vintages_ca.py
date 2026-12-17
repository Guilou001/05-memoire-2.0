"""Publications successives du PIB mensuel et des mesures d'inflation fondamentale au Canada."""

from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
import pandas as pd

TABLES = ("36100491", "18100259")
SOURCE = "https://www150.statcan.gc.ca/n1/tbl/csv/{}-eng.zip"
CUTOFF = pd.Timestamp("2024-06-30")


def download_ca(directory: Path):
    """Garde chaque archive localement, y compris le tableau du PIB de plus de 500 Mo."""
    directory.mkdir(parents=True, exist_ok=True)
    for code in TABLES:
        path = directory / f"{code}.zip"
        if not path.exists():
            tmp = path.with_suffix(".part")
            with urlopen(SOURCE.format(code), timeout=180) as response, tmp.open("wb") as out:
                shutil.copyfileobj(response, out, length=2**20)
            with ZipFile(tmp) as z:
                z.getinfo(f"{code}.csv")
            tmp.replace(path)


def extract_gdp(directory: Path) -> Path:
    """Réduit le tableau de 10 Go par blocs, sans décompresser toutes les branches sur disque."""
    path = directory / "36100491.zip"
    with path.open("rb") as f:
        fingerprint = hashlib.file_digest(f, "sha256").hexdigest()
    cache = directory / f"pib-{fingerprint}.csv"
    if cache.exists():
        return cache
    tmp = cache.with_suffix(".part")
    subset = re.compile(rb'\[T00[123]\]"')
    with ZipFile(path) as z, z.open("36100491.csv") as stream, tmp.open("wb") as out:
        out.write(stream.readline())
        while block := stream.read(2**22):
            if not block.endswith(b"\n"):
                block += stream.readline()
            for match in subset.finditer(block):
                left = block.rfind(b"\n", 0, match.start()) + 1
                right = block.find(b"\n", match.end())
                out.write(block[left : right if right >= 0 else None] + b"\n")
    tmp.replace(cache)
    return cache


def materialize(frame: pd.DataFrame, group: str, *, growth: bool) -> pd.DataFrame:
    """Trois séries par groupe, transformées séparément dans chaque édition."""
    rows = frame.dropna(subset=["VALUE"]).copy()
    rows["release"] = pd.to_datetime(rows["Release"], format="%B %d, %Y")
    rows["period"] = pd.to_datetime(rows["REF_DATE"], format="%Y-%m")
    rows = rows.loc[rows.release <= CUTOFF]
    values = rows.pivot(index=["release", "period"], columns=group, values="VALUE").sort_index()
    if values.shape[1] != 3:
        raise ValueError("Trois séries attendues dans chaque tableau.")
    if growth:
        # Deux montants d'un même millésime afin de ne jamais mélanger les années de base.
        reference = values.index.get_level_values("period").to_period("M").asi8
        consecutive = np.diff(reference, prepend=-(10**6)) == 1
        values = np.log(values.where(values > 0)).groupby(level="release").diff().loc[consecutive] * 100
    return values.dropna().add_prefix("m_")


def sources(directory: Path):
    gdp = pd.read_csv(extract_gdp(directory), low_memory=False)
    gdp = gdp.loc[
        (gdp["Seasonal adjustment"] == "Seasonally adjusted at annual rates") & gdp["Prices"].str.startswith("Chained")
    ].copy()
    gdp["category"] = gdp["North American Industry Classification System (NAICS)"].str.extract(
        r"\[(T00[123])\]", expand=False
    )
    with ZipFile(directory / "18100259.zip") as z, z.open("18100259.csv") as f:
        cpi = pd.read_csv(f, low_memory=False)
    cpi = cpi.loc[cpi["Alternative measures"].str.contains("year-over-year")].copy()
    cpi["category"] = cpi["Alternative measures"].str.extract(r"(CPI-(?:common|median|trim))", expand=False)
    return {"pib": materialize(gdp, "category", growth=True), "ipc": materialize(cpi, "category", growth=False)}


def compare_releases(values: pd.DataFrame, dates: pd.DatetimeIndex):
    """Apparie les versions des mêmes mois avant de mesurer séparément le délai."""
    if not values.index.is_unique or not values.index.is_monotonic_increasing:
        raise ValueError("Les dates de publication et de référence doivent être uniques et ordonnées.")
    releases = values.index.get_level_values("release").unique()
    archived = releases[releases <= CUTOFF]
    reference = values.loc[archived[-1]]
    rows, calendar = [], []
    for date in dates:
        past = archived[archived < date]
        if len(past) == 0:
            raise ValueError(f"Aucune publication avant {date.date()}.")
        release = past[-1]
        latest = values.loc[release]
        wanted = date - pd.DateOffset(months=2)
        observed = latest.index[latest.index <= wanted].max()
        if pd.isna(observed):
            raise ValueError("Aucune période admissible.")
        rows.append(np.stack([latest.loc[observed], reference.loc[observed], reference.loc[wanted]]))
        calendar.append(
            (release, observed, archived[-1], wanted.to_period("M").ordinal - observed.to_period("M").ordinal)
        )
    cube = np.array(rows)
    if not np.isfinite(cube).all():
        raise ValueError("Comparaison incomplète.")
    names = ["historique", "revise_dates", "revise"]
    panels = {k: pd.DataFrame(cube[:, i], index=dates, columns=values.columns) for i, k in enumerate(names)}
    cal = pd.DataFrame(calendar, index=dates, columns=["publication", "observation", "reference", "retard"])
    return panels, cal


EXPECTED = {
    "historique": "10d1e76a238315f2587c486f2612f024efd9199d9f48d99848c9fb7ddd678602",
    "revise_dates": "ddaf2f6c92c8f5a18e20ff9b2bc2c58b2e4dbeb7217607f970771660e9a3947a",
    "revise": "cc332b40d0c15cbf295127a8c0ebb671768a7518a518c6b1e9e2d22f89679616",
}


def check_inputs(panels):
    """Vérifie les séries effectivement utilisées, indépendamment des ajouts après juin 2024."""
    for key, expected in EXPECTED.items():
        digest = hashlib.sha256(panels[key].to_csv(float_format="%.10f").encode()).hexdigest()
        if digest != expected:
            raise ValueError(f"Le tableau {key} diffère de celui de l’étude. Vérifier les archives et le cache du PIB.")


def load_canada(directory: Path):
    dates = pd.date_range("2017-01", "2024-04", freq="MS", name="date")
    components, calendar = {}, []
    for label, source in sources(directory).items():
        panels, cal = compare_releases(source, dates)
        for k, frame in panels.items():
            components.setdefault(k, []).append(frame)
        calendar.append(cal.add_prefix(label + "_"))
    return {k: pd.concat(frames, axis=1) for k, frames in components.items()}, pd.concat(calendar, axis=1)
