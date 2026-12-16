"""Séparation chronologique et contrôle auxiliaire sur des blocs de dates.

Au début du mois m, le rendement du mois m-1 se termine à la première clôture
de m, après la décision. La dernière cible utilisable est donc celle de m-2.
Les combinaisons de blocs font aussi intervenir des observations ultérieures.
Elles servent uniquement à décrire la stabilité entre périodes.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd


def contiguous_groups(dates: pd.DatetimeIndex, n_groups: int) -> pd.Series:
    """Attribue chaque date (unique, triée) à un bloc contigu 0..n_groups-1, de tailles quasi égales."""
    unique = pd.DatetimeIndex(sorted(set(dates)))
    labels = np.floor(np.arange(len(unique)) * n_groups / len(unique)).astype(int)
    return pd.Series(labels, index=unique)


def purge_train_dates(
    train_dates: pd.DatetimeIndex, test_dates: pd.DatetimeIndex, embargo_months: int
) -> pd.DatetimeIndex:
    """Retire de l'entraînement les mois à moins de ``embargo_months`` d'un mois de test."""
    if embargo_months < 0:
        raise ValueError("Un embargo négatif est impossible.")
    if embargo_months == 0:
        return train_dates
    test = pd.DatetimeIndex(sorted(set(test_dates)))
    keep = []
    for d in train_dates:
        gap = np.min(np.abs(test.to_period("M").asi8 - d.to_period("M").ordinal))
        if gap > embargo_months:
            keep.append(d)
    return pd.DatetimeIndex(keep)


def cpcv_splits(
    dates: pd.DatetimeIndex, n_groups: int = 8, k_test: int = 2, embargo_months: int = 1
) -> list[tuple[pd.DatetimeIndex, pd.DatetimeIndex]]:
    """Liste de (dates d'entraînement purgées, dates de test) pour chaque combinaison de blocs de test."""
    groups = contiguous_groups(dates, n_groups)
    splits = []
    for combo in combinations(range(n_groups), k_test):
        test_dates = groups.index[groups.isin(combo)]
        train_dates = groups.index[~groups.isin(combo)]
        splits.append((purge_train_dates(train_dates, test_dates, embargo_months), test_dates))
    return splits


def walk_forward_splits(
    dates: pd.DatetimeIndex,
    first_test: str,
    step_months: int = 12,
) -> list[tuple[pd.DatetimeIndex, pd.DatetimeIndex]]:
    """Fenêtre croissante classique : entraînement sur tout le passé, test sur le bloc suivant."""
    unique = pd.DatetimeIndex(sorted(set(dates)))
    if step_months < 1:
        raise ValueError("Pas de réestimation invalide.")
    start = pd.Timestamp(first_test)
    splits = []
    t = start
    while t <= unique.max():
        t_end = t + pd.DateOffset(months=step_months)
        test = unique[(unique >= t) & (unique < t_end)]
        train = completed_months(unique, t)
        if len(test) and len(train) >= 24:
            splits.append((train, test))
        t = t_end
    return splits


def completed_months(dates: pd.DatetimeIndex, decision) -> pd.DatetimeIndex:
    """Écarte les rendements qui se terminent après la décision de début de mois."""
    return dates[dates < pd.Timestamp(decision) - pd.DateOffset(months=1)]
