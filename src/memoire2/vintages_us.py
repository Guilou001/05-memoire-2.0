"""FRED-MD aux dates de formation mensuelles, avec deux contrefactuels de juin 2024.

À la première séance de t, on lit exclusivement le millésime t−2. Pour
chaque série, on retient la dernière transformation calculable sur des mois
consécutifs de ce fichier, au plus tard en t−3. Cette ligne reste ensuite figée.
La Fed peut annoncer le fichier au cours du mois suivant son millésime.
"""

from __future__ import annotations

import csv
import hashlib
import re
from contextlib import ExitStack
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
import pandas as pd

SOURCE = "https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/"
ARCHIVES = {
    "1999.zip": (
        "historical_fred-md.zip?sc_lang=en&hash=8A23C5FAF7A0D743A353D77DF4704028",
        "3434963f26fbf1aa2e6ff06fd43e1f7b2318ab1a529fa38ac28762f84736a9bb",
    ),
    "2015.zip": (
        "historical-vintages-of-fred-md-2015-01-to-2025-12.zip",
        "7cf486e5f7fe6142fa47f78dedbb290111cfdd0ff6ac2273400110103271e41e",
    ),
}
MONTHLY_HASHES = {
    "2026-01": "c74addecd3279b928ab3a968fdc328ec4ada5cb02c98afa98e1ce406207091df",
    "2026-02": "618fa325fdf4e2d8ec186050e064c99d53d2cfb8f331c4f3966c60b5e17334bd",
    "2026-03": "630110f3e4ab8a0555453621b829b44dcb6e8694ce10ca9061673f1d123ec205",
    "2026-04": "5d1b4008d3b4d5cb14883c395e8d1d80750b8b0a4f301e24c91f3f6710621663",
    "2026-05": "2221763e2bac69955723110c06bc5c39df200a0de246116ca768f50de88ef4d0",
}
# Chaque millésime doit fournir les mêmes codes pour le panier choisi.
CODES = {
    2: "CUMFNS UNRATE FEDFUNDS TB3MS GS5 GS10",
    4: "HOUST PERMIT",
    5: "RPI INDPRO CLF16OV PAYEMS MANEMP EXCAUSx",
    6: "M1SL M2SL CPIAUCSL PCEPI",
}
TRANSFORMS = {name: code for code, names in CODES.items() for name in names.split()}
COLUMNS = tuple(TRANSFORMS)
REFERENCE = pd.Period("2024-06", freq="M")


def _paths(raw_dir: Path, end: str, download: bool = False) -> dict[str, Path]:
    """Vérifie les fichiers sources avant toute lecture. Aucune mise à jour silencieuse."""
    cutoff = str(pd.Period(end, freq="M") - 2)
    if cutoff > max(MONTHLY_HASHES):
        raise ValueError("Millésime FRED-MD sans empreinte vérifiée.")
    directory = Path(raw_dir) / "vintages_us"
    sources = dict(ARCHIVES)
    for month, digest in MONTHLY_HASHES.items():
        if month <= cutoff:
            sources[f"{month}.csv"] = f"monthly/{month}-md.csv", digest
    files = {}
    for name, (suffix, digest) in sources.items():
        path = directory / name
        if download and not path.exists():
            directory.mkdir(parents=True, exist_ok=True)
            with urlopen(SOURCE + suffix, timeout=120) as stream:
                content = stream.read()
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError(f"Empreinte SHA-256 différente pour {name}.")
            path.write_bytes(content)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Empreinte SHA-256 différente pour {name}.")
        files[name] = path
    return files


def download_vintages(raw_dir: Path, end: str = "2024-04") -> None:
    """Télécharge et vérifie les fichiers jusqu’au dernier mois de formation demandé."""
    _paths(raw_dir, end, download=True)


def _read(content: bytes, vintage: pd.Period, *, complete: bool = False) -> np.ndarray:
    """Lit les douze derniers mois ou le millésime de référence au complet."""
    lines = content.splitlines()
    if len(lines) < 5:
        raise ValueError("Trois mois au minimum sont requis pour les différences secondes.")
    text = b"\n".join(lines if complete else lines[:2] + lines[2:][-12:]).decode("utf-8-sig")
    reader = csv.reader(text.splitlines())
    names, codes = next(reader), next(reader)
    if len(names) != len(codes) or codes[0].strip().lower().rstrip(":") not in {"transform", "tcode"}:
        raise ValueError(f"En-tête FRED-MD non reconnu pour {vintage}.")
    fields = [names.index(name) for name in COLUMNS]
    if any(
        names.count(name) != 1 or int(codes[i]) != TRANSFORMS[name] for name, i in zip(COLUMNS, fields, strict=True)
    ):
        raise ValueError(f"Série ambiguë ou transformation modifiée dans le millésime {vintage}.")
    rows = list(reader)
    levels = np.empty((len(rows), len(fields)))
    for pos, row in enumerate(rows):
        month, day, year = map(int, row[0].split("/"))
        if not 1 <= month <= 12 or day != 1 or year * 12 + month != vintage.year * 12 + vintage.month - len(rows) + pos:
            raise ValueError(f"Mois absent ou postérieur au calendrier du millésime {vintage}.")
        if len(row) < max(fields) + 1:
            raise ValueError(f"Ligne de données incomplète dans {vintage}.")
        levels[pos] = [float(row[i]) if row[i].strip() else np.nan for i in fields]
    return levels


def _transform(levels: np.ndarray) -> np.ndarray:
    """Codes FRED-MD 2, 4, 5 et 6. Une donnée manquante invalide la transformation correspondante."""
    codes = np.array(list(TRANSFORMS.values()))
    values = levels.astype(float, copy=True)
    logged = codes >= 4
    if (values[:, logged] <= 0).any():
        raise ValueError("Une transformation logarithmique requiert un niveau strictement positif.")
    values[:, logged] = np.log(values[:, logged])
    diff = codes != 4
    values[:, diff] = np.diff(values[:, diff], axis=0, prepend=np.nan)
    values[:, codes == 6] = np.diff(values[:, codes == 6], axis=0, prepend=np.nan)
    return values


def _last_observed(transformed: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Valeurs et retards supplémentaires par rapport au mois t−3."""
    valid = np.isfinite(transformed[::-1])
    if not valid.any(axis=0).all():
        raise ValueError("Aucune transformation disponible sur les douze derniers mois.")
    delays = valid.argmax(axis=0)
    return transformed[::-1][delays, np.arange(len(delays))], delays


def _row(content: bytes, vintage: pd.Period) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(vintage, pd.Period) or vintage.freqstr != "M":
        raise ValueError("La date du millésime doit être une période mensuelle.")
    return _last_observed(_transform(_read(content, vintage)))


def historical_row(content: bytes, vintage: pd.Period) -> pd.DataFrame:
    """Un fichier mensuel FRED-MD daté par l'appelant, indexé deux mois plus tard.

    La série mensuelle doit s'arrêter le mois précédant le millésime. Vérifier
    séparément la date de publication et l'intégrité du fichier transmis.
    """
    values, _ = _row(content, vintage)
    index = pd.DatetimeIndex([(vintage + 2).to_timestamp()], name="date")
    return pd.DataFrame([values], index=index, columns=COLUMNS).add_prefix("m_")


def _members(stack: ExitStack, files: dict[str, Path]) -> dict[str, tuple[ZipFile, str]]:
    members = {}
    for key in ARCHIVES:
        archive = stack.enter_context(ZipFile(files[key]))
        for name in archive.namelist():
            match = re.fullmatch(r"(?:FRED-MD[-_])?(\d{4})[m-](\d{2})\.csv", Path(name).name)
            if not match:
                continue
            label = "-".join(match.groups())
            if label in members:
                raise ValueError(f"Deux fichiers pour le millésime {label}.")
            members[label] = archive, name
    return members


def _load(raw_dir: Path, start: str, end: str, *, compare: bool):
    dates = pd.period_range(start, end, freq="M")
    if dates.empty or (compare and dates[-1] > REFERENCE - 2):
        raise ValueError("Période incompatible avec la comparaison à juin 2024.")
    files = _paths(raw_dir, end)
    n, k = len(dates), len(COLUMNS)
    values = np.empty((n, k))
    delays = np.empty((n, k), dtype=int)
    with ExitStack() as stack:
        members = _members(stack, files)
        for i, month in enumerate(dates - 2):
            label = str(month)
            if label in members:
                archive, name = members[label]
                content = archive.read(name)
            else:
                path = files.get(f"{label}.csv")
                if path is None:
                    raise ValueError(f"Millésime FRED-MD absent pour {label}.")
                content = path.read_bytes()
            values[i], delays[i] = _row(content, month)
        # Le premier mois au-delà de t−2 correspond au délai de publication imposé.
        delays += 1
        matrices = {"historique": values}
        if compare:
            archive, name = members[str(REFERENCE)]
            revised = _transform(_read(archive.read(name), REFERENCE, complete=True))
            # La dernière ligne du millésime de juin 2024 décrit mai 2024.
            rows = len(revised) - 1 - ((REFERENCE - 1).ordinal - (dates - 2).asi8)
            if np.min(rows[:, None] - delays) < 0:
                raise ValueError("L’historique de référence est trop court.")
            matrices["revise_dates"] = revised[rows[:, None] - delays, np.arange(k)]
            matrices["revise"] = revised[rows]
            if not all(np.isfinite(v).all() for v in matrices.values()):
                raise ValueError("Les observations révisées ne couvrent pas les mêmes dates.")
    index = dates.to_timestamp().rename("date")
    panels = {key: pd.DataFrame(v, index=index, columns=COLUMNS).add_prefix("m_") for key, v in matrices.items()}
    calendar = pd.DataFrame(delays, index=index, columns=COLUMNS)
    calendar.insert(0, "millesime", (dates - 2).astype(str))
    return panels, calendar


def load_historical(raw_dir: Path, start: str = "2001-02", end: str = "2024-04") -> pd.DataFrame:
    """Une ligne par mois de formation, sans lire le millésime de comparaison."""
    return _load(raw_dir, start, end, compare=False)[0]["historique"]


def load_vintages(
    raw_dir: Path, start: str = "2001-02", end: str = "2024-04"
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Millésimes historiques et révisions de juin 2024, à dates identiques puis à t−2."""
    return _load(raw_dir, start, end, compare=True)


def historical_calendar(raw_dir: Path, start: str = "2001-02", end: str = "2026-06") -> pd.DataFrame:
    """Nombre de mois supplémentaires au-delà de deux pour chaque série à chaque décision."""
    return _load(raw_dir, start, end, compare=False)[1]
