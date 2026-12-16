"""Table des titres à chaque formation mensuelle.

Le programme choisit les positions avant la première séance du mois. Il dispose des
clôtures du mois précédent et, par hypothèse, des observations économiques antérieures
de deux mois. Les données ont été révisées. Ce décalage ne reconstitue ni le calendrier
exact des publications ni les chiffres effectivement disponibles à chaque date.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from memoire2.data import execution_prices, monthly_returns, prior_close_prices, read_macro, read_prices_daily

CHARACTERISTICS = ("mom_1", "mom_3", "mom_6", "mom_12_2", "vol_12m", "vol_1m", "maxret_1m")


def characteristics(prices_daily: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Sept caractéristiques calculées sur des cours strictement antérieurs au mois t."""
    pm = prior_close_prices(prices_daily)
    r = monthly_returns(pm)  # rendement du mois civil précédent
    daily_ret = prices_daily.pct_change(fill_method=None)
    month_of = daily_ret.index.to_period("M")
    vol_1m = daily_ret.groupby(month_of).std()
    maxret = daily_ret.groupby(month_of).max()
    # tamponner fin de mois -> 1er du mois suivant (disponible à la formation t)
    vol_1m.index = (vol_1m.index + 1).to_timestamp()
    maxret.index = (maxret.index + 1).to_timestamp()
    out = {
        "mom_1": r,
        "mom_3": pm.pct_change(3, fill_method=None),
        "mom_6": pm.pct_change(6, fill_method=None),
        "mom_12_2": pm.shift(1).pct_change(11, fill_method=None),  # 12 mois en sautant le dernier
        "vol_12m": r.rolling(12).std(),
        "vol_1m": vol_1m,
        "maxret_1m": maxret,
    }
    return {k: v.reindex(pm.index) for k, v in out.items()}


def rank_normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Rangs transversaux dans [-0,5 ; 0,5] ligne par ligne (chaque date se normalise seule)."""
    n = df.notna().sum(axis=1)
    return df.rank(axis=1).sub(1).div(n - 1, axis=0).sub(0.5).where(df.notna())


def available_macro(macro: pd.DataFrame, dates: pd.DatetimeIndex, lag: int) -> pd.DataFrame:
    """Décale les mois civils et fige la liste des indicateurs à la première formation.

    Une absence ponctuelle reprend la dernière valeur. En cas d'interruption prolongée,
    on revient à la moyenne des observations antérieures de la série transformée.
    """
    if lag < 1:
        raise ValueError("Le mois de formation ne peut pas être observé à son début.")
    observations = dates - pd.DateOffset(months=lag)
    if observations.min() < macro.index.min() or observations.max() > macro.index.max():
        raise ValueError("Le calendrier des données économiques ne couvre pas les mois demandés.")
    macro = macro.sort_index().asfreq("MS")
    filled = macro.ffill(limit=1).fillna(macro.expanding().mean())
    result = filled.loc[observations]
    result = result.loc[:, result.iloc[0].notna()].copy()
    if result.empty or result.isna().any().any():
        raise ValueError("Les données économiques ne permettent pas de construire un panel complet.")
    result.index = dates
    return result


def build_panel(country: str, raw_dir: Path, macro_lag: int = 2) -> pd.DataFrame:
    """Caractéristiques connues avant t et rendement entre les premières clôtures de t et t+1."""
    prices = read_prices_daily(country, raw_dir)
    execution = execution_prices(prices)
    target = execution.shift(-1).div(execution).sub(1)
    chars = {k: rank_normalize(v).stack() for k, v in characteristics(prices).items()}
    panel = pd.DataFrame(chars).dropna()
    panel.index.names = ["date", "ticker"]
    # La dernière date n'a pas de clôture de sortie. Le choix des titres aux autres
    # dates doit rester indépendant de leur rendement futur, même s'il est absent.
    panel = panel.loc[panel.index.get_level_values("date") < execution.index[-1]]
    panel["target"] = target.stack().reindex(panel.index)
    if panel.empty or panel["target"].isna().any():
        raise ValueError("Un historique suffisant et un rendement réalisé par titre admissible sont requis.")
    dates = panel.index.get_level_values("date").unique().sort_values()
    macro = available_macro(read_macro(country, raw_dir), dates, macro_lag)
    return panel.join(macro.add_prefix("m_"), on="date").sort_index()


def macro_columns(panel: pd.DataFrame) -> list[str]:
    return [c for c in panel.columns if c.startswith("m_")]
