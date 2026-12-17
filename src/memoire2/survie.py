"""Univers sectoriel américain renouvelé chaque année par Kenneth French.

Les données contiennent les rendements quotidiens des portefeuilles, sans
les rendements individuels de leurs membres. Le premier jour du mois fixe
le prix d'exécution, la dernière clôture précédente fixe les caractéristiques.
"""

from __future__ import annotations

import hashlib
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from memoire2.data import execution_prices
from memoire2.panel import characteristics, rank_normalize

FILE = "49_Industry_Portfolios_daily_CSV.zip"
URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/" + FILE
HEADERS = {"value": b"Average Value Weighted Returns -- Daily", "equal": b"Average Equal Weighted Returns -- Daily"}


def _daily_block(path: Path, end: str, weighting: str) -> bytes:
    """Sélectionne la table et les dates avant de convertir les rendements."""
    if weighting not in HEADERS:
        raise ValueError("Pondération attendue : value ou equal.")
    stop = pd.Timestamp(end).strftime("%Y%m%d").encode()
    with zipfile.ZipFile(path) as archive:
        (name,) = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        with archive.open(name) as stream:
            for row in stream:
                if row.strip() == HEADERS[weighting]:
                    break
            else:
                raise ValueError("Table quotidienne introuvable.")
            header = next(stream)
            columns = header.strip().split(b",")[1:]
            if len(set(columns)) != 49 or len(columns) != 49:
                raise ValueError("Les 49 secteurs attendus doivent être distincts.")
            rows = [header]
            for line in stream:
                if not line.strip():
                    break
                date = line.partition(b",")[0].strip()
                if len(date) != 8 or not date.isdigit():
                    raise ValueError("Date de séance invalide.")
                if date > stop:
                    break
                if date >= b"20000101":
                    rows.append(line)
    return b"".join(rows)


def daily_returns(path: Path, *, end: str = "2024-05-01", weighting: str = "value") -> pd.DataFrame:
    """Rendements simples quotidiens exprimés en fraction."""
    block = _daily_block(path, end, weighting)
    data = pd.read_csv(io.BytesIO(block), index_col=0, dtype=float)
    data.index = pd.to_datetime(data.index.astype("int64").astype(str), format="%Y%m%d")
    data.columns = data.columns.str.strip()
    if data.empty or not data.index.is_unique or not data.index.is_monotonic_increasing:
        raise ValueError("Séances absentes, dupliquées ou hors séquence.")
    if not data.columns.is_unique or data.shape[1] != 49:
        raise ValueError("Il faut 49 secteurs distincts.")
    if not np.isfinite(data.to_numpy()).all() or (data <= -99.99).any().any():
        raise ValueError("Rendement manquant ou hors domaine pour au moins un secteur.")
    data = data / 100
    data.attrs["sha256"] = hashlib.sha256(block).hexdigest()
    return data


def read_sectors(path: Path, *, end: str = "2024-05-01", weighting: str = "value") -> pd.DataFrame:
    """Indices cumulés quotidiens de janvier 2000 à la dernière séance au plus tard à end."""
    data = daily_returns(path, end=end, weighting=weighting)
    wealth = (1 + data).cumprod()
    wealth.attrs["sha256"] = data.attrs["sha256"]
    return wealth


def direct_outcomes(daily: pd.DataFrame) -> pd.DataFrame:
    """Composer les séances suivant l’entrée, jusqu’à la séance de sortie incluse."""
    starts = np.flatnonzero(~daily.index.to_period("M").duplicated())
    months = daily.index[starts[:-1]].to_period("M").to_timestamp()
    factors = 1 + daily.to_numpy()
    rows = [factors[a + 1 : b + 1].prod(axis=0) - 1 for a, b in zip(starts[:-1], starts[1:], strict=True)]
    return pd.DataFrame(rows, index=months, columns=daily.columns)


def sector_panel(prices: pd.DataFrame) -> pd.DataFrame:
    """Table d'estimation à sept caractéristiques, sans les indicateurs économiques."""
    if not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("Historique quotidien incomplet ou indice non positif.")
    execution = execution_prices(prices)
    target = execution.shift(-1).div(execution).sub(1)
    raw = characteristics(prices)
    # Les rendements du fichier quotidien sont au centième de pour cent.
    # Revenir à cette précision empêche un quotient d’indices cumulés
    # de départager deux hausses maximales réellement identiques.
    raw["maxret_1m"] = raw["maxret_1m"].round(4)
    chars = {name: rank_normalize(frame).stack() for name, frame in raw.items()}
    panel = pd.DataFrame(chars).dropna()
    panel.index.names = ["date", "ticker"]
    panel = panel.loc[panel.index.get_level_values("date") < execution.index[-1]]
    panel["target"] = target.stack().reindex(panel.index)
    if panel.empty or panel.isna().any().any():
        raise ValueError("Historique insuffisant pour former les prévisions et les rendements.")
    return panel.sort_index()


def delay_prices(panel: pd.DataFrame, lag: int = 4) -> pd.DataFrame:
    """Le signal observé à la fin de t−1 est décalé de lag−1 mois. La cible reste celle de t."""
    if lag < 1:
        raise ValueError("Le délai doit être au moins d’un mois.")
    chars = panel.drop(columns="target").reset_index()
    chars["date"] += pd.DateOffset(months=lag - 1)
    return chars.set_index(["date", "ticker"]).join(panel[["target"]], how="inner", validate="one_to_one")


def delayed_forecast(model, design: pd.DataFrame, lag: int = 4) -> pd.DataFrame:
    """À chaque estimation annuelle, le même calendrier vaut pour les cours et les cibles connues."""
    from sklearn.base import clone

    from memoire2.validation import walk_forward_splits

    if lag < 1:
        raise ValueError("Le délai doit être au moins d’un mois.")
    dates = design.index.get_level_values("date")
    x = design.drop(columns="target")
    frames = []
    for train, test in walk_forward_splits(dates, first_test="2008-01-01", step_months=12):
        # En janvier, une clôture connue fin septembre permet d’inclure la position
        # d’août, dénouée début septembre. Celle de septembre finit en octobre.
        known = dates.isin(train[train < test[0] - pd.DateOffset(months=lag)])
        fitted = clone(model).fit(x.loc[known], design.target.loc[known].to_numpy())
        current = x.loc[dates.isin(test)]
        frames.append(pd.Series(fitted.predict(current), index=current.index))
    return pd.concat(frames).unstack("ticker")
