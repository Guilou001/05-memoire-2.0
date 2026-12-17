"""Construction et rééquilibrage mensuel des portefeuilles.

Les ordres sont exprimés en proportion de l'actif net juste avant transaction. Le solde de
trésorerie, positif ou négatif, ne porte pas intérêt. Il finance les frais d'achat et de vente
(10 points de base par montant échangé par défaut). On part de liquidités au début de chaque
bloc de mois consécutifs et on valorise les positions finales sans les liquider.
"""

from __future__ import annotations

from math import fsum

import numpy as np
import pandas as pd


def quantile_weights(pred_row: pd.Series, quantile: float = 0.2) -> pd.Series:
    """Chaque extrémité du classement reçoit une unité de capital avant compensation.

    Les titres ex æquo se partagent les places disponibles au seuil. Si le même groupe
    figure des deux côtés, les ordres opposés se compensent sans accroître les autres
    positions. Un classement constant conduit donc à des poids tous nuls.
    """
    values = pred_row.to_numpy(dtype=float, na_value=np.nan)
    return pd.Series(_quantile_matrix(values[None, :], quantile)[0], index=pred_row.index)


def _quantile_matrix(scores: np.ndarray, quantile: float) -> np.ndarray:
    """Classe les titres en une opération NumPy, sans mêler les dates entre elles."""
    if not 0 < quantile <= 0.5:
        raise ValueError("La fraction à retenir doit être supérieure à zéro et ne pas dépasser 50 %.")
    valid = np.isfinite(scores)
    count = valid.sum(axis=1)
    active = count >= 2
    weights = np.zeros_like(scores, dtype=float)
    if not active.any():
        return weights

    # Les scores absents suivent les scores admissibles. Les seuils de chaque mois
    # dépendent uniquement du nombre de titres disponibles ce mois-là.
    size = count[active]
    n = np.clip(np.rint(size * quantile).astype(int), 1, size // 2)
    available = valid[active]
    x = np.where(available, scores[active], np.inf)
    ordered = np.sort(x, axis=1)
    rows = np.arange(len(n))
    high = ordered[rows, size - n, None]
    low = ordered[rows, n - 1, None]

    def side(threshold: np.ndarray, selected: np.ndarray) -> np.ndarray:
        tied = x == threshold
        slots = n - selected.sum(axis=1)
        share = slots / tied.sum(axis=1)
        return (selected + tied * share[:, None]) / n[:, None]

    # Une ligne constante produit deux pondérations identiques et un ordre net nul.
    weights[active] = side(high, (x > high) & available) - side(low, x < low)
    return weights


def _portfolio_returns(weights: pd.DataFrame, realized: pd.DataFrame, fee: float) -> pd.DataFrame:
    """Facture chaque ordre sur le montant réellement échangé, y compris à la constitution."""
    if fee < 0 or not np.isfinite(fee):
        raise ValueError("Le coût par unité échangée doit être positif ou nul.")
    if weights.empty or not weights.index.is_monotonic_increasing or not weights.index.is_unique:
        raise ValueError("Les dates de formation doivent être présentes, uniques et croissantes.")
    if not weights.columns.is_unique:
        raise ValueError("Chaque titre doit apparaître une seule fois.")
    realized = realized.reindex(index=weights.index, columns=weights.columns)
    monthly = realized.to_numpy(dtype=float, na_value=np.nan)
    targets = weights.to_numpy(dtype=float)
    if ((targets != 0) & ~np.isfinite(monthly)).any():
        raise ValueError("Un rendement manque pour un titre en portefeuille.")
    monthly = np.where(targets != 0, monthly, 0.0)

    # Les périodes de validation peuvent juxtaposer des blocs distincts. Les indices
    # non datés représentent, par convention, une suite de mois consécutifs.
    dates = weights.index
    starts = np.zeros(len(dates), dtype=bool)
    if isinstance(dates, pd.DatetimeIndex):
        starts[1:] = np.diff(dates.to_period("M").asi8) != 1

    # Le calcul des frais reste séquentiel puisque le capital du mois suivant
    # dépend des ordres exécutés ce mois-ci. fsum préserve l’invariance à la
    # permutation des colonnes, même si les contributions s’annulent presque.
    advances = targets * (1 + monthly)
    contributions = targets * monthly
    turnover = np.empty(len(dates))
    gross = np.empty(len(dates))
    net = np.empty(len(dates))
    previous = np.zeros(len(weights.columns))
    for i, w in enumerate(targets):
        if starts[i]:
            previous.fill(0)
        turnover[i] = fsum(np.abs(w - previous))
        gross[i] = fsum(contributions[i])
        net[i] = gross[i] - fee * turnover[i]
        if 1 + net[i] <= 0:
            raise ValueError(f"L’actif net est épuisé à la date {dates[i]}.")
        previous = advances[i] / (1 + net[i])
    return pd.DataFrame(
        {
            "gross": gross,
            "net": net,
            "turnover": turnover,
            "n_long": (targets > 0).sum(axis=1),
            "n_short": (targets < 0).sum(axis=1),
        },
        index=dates.rename("date"),
    )


def long_short_returns(
    predictions: pd.DataFrame, realized: pd.DataFrame, quantile: float = 0.2, fee: float = 0.001
) -> pd.DataFrame:
    """Les prévisions datées de t déterminent les positions détenues de t à t+1."""
    scores = predictions.to_numpy(dtype=float, na_value=np.nan)
    weights = pd.DataFrame(_quantile_matrix(scores, quantile), index=predictions.index, columns=predictions.columns)
    return _portfolio_returns(weights, realized, fee)


def equal_weight_returns(realized: pd.DataFrame, fee: float = 0.001) -> pd.DataFrame:
    """À chaque date, investir à parts égales dans tous les titres de l'univers fixé."""
    if realized.empty:
        raise ValueError("La référence équipondérée exige des titres et des dates.")
    weights = pd.DataFrame(1 / len(realized.columns), index=realized.index, columns=realized.columns)
    return _portfolio_returns(weights, realized, fee)


def momentum_vol_benchmark(
    panel: pd.DataFrame, mom_raw: pd.DataFrame, vol_raw: pd.DataFrame, quantile: float = 0.2, fee: float = 0.001
) -> pd.DataFrame:
    """Classement sans apprentissage selon le rendement passé rapporté à sa volatilité.

    Les deux variables sont recalculées à partir des prix avant conversion en rangs.
    Le panel détermine les dates et les titres admissibles. Un titre dont la volatilité
    est nulle ne reçoit pas de score.
    """
    realized = panel["target"].unstack("ticker")
    available = panel["mom_12_2"].unstack("ticker").notna()
    score = mom_raw / vol_raw.where(vol_raw > 0)
    score = score.reindex(index=realized.index, columns=realized.columns).where(available)
    return long_short_returns(score, realized, quantile, fee)
