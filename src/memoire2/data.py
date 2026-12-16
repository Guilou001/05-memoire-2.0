"""Cours quotidiens et variables économiques du mémoire.

Le premier jour civil du mois désigne le mois de formation. Pour ce mois, on distingue
la clôture précédente (information) de la première clôture négociée (exécution).
Les lignes économiques désignent le mois observé, pas leur date de publication.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

FILES = {
    "canada": "canadian_stocks_2000-01-01_to_2024-06-01.csv",
    "usa": "us_stocks_2000-01-01_to_2024-06-01.csv",
}
MACRO_FILES = {"canada": ("macro_data.csv", ","), "usa": ("Fred-MD.csv", ";")}
BENCHMARKS = {"canada": "TSX60_2000-01-01_to_2024-06-01.csv", "usa": "SP500_2000-01-01_to_2024-06-01.csv"}

# Métadonnées de la ligne Transform de FRED-MD_2024m06.csv. L'extrait du mémoire contient
# les mêmes 785 mois et 126 variables, sans cette ligne. Ne pas supposer l'ordre des colonnes.
# https://www.stlouisfed.org/research/economists/mccracken/fred-databases (archives FRED-MD)
_FRED_GROUPS = {
    1: "CES0600000007 AWHMAN COMPAPFFx TB3SMFFM TB6SMFFM T1YFFM T5YFFM T10YFFM AAAFFM BAAFFM VIXCLSx",
    2: "CUMFNS HWI HWIURATIO UNRATE UEMPMEAN AWOTMAN ISRATIOx CONSPI FEDFUNDS CP3Mx TB3MS TB6MS GS1 GS5 GS10 AAA BAA UMCSENTx",
    4: "HOUST HOUSTNE HOUSTMW HOUSTS HOUSTW PERMIT PERMITNE PERMITMW PERMITS PERMITW",
    5: (
        "RPI W875RX1 DPCERA3M086SBEA CMRMTSPLx RETAILx INDPRO IPFPNSS IPFINAL IPCONGD IPDCONGD IPNCONGD "
        "IPBUSEQ IPMAT IPDMAT IPNMAT IPMANSICS IPB51222S IPFUELS CLF16OV CE16OV UEMPLT5 UEMP5TO14 UEMP15OV "
        "UEMP15T26 UEMP27OV CLAIMSx PAYEMS USGOOD CES1021000001 USCONS MANEMP DMANEMP NDMANEMP SRVPRD USTPU "
        "USWTRADE USTRADE USFIRE USGOVT ACOGNO AMDMNOx ANDENOx AMDMUOx BUSINVx M2REAL TWEXAFEGSMTHx "
        "EXSZUSx EXJPUSx EXUSUKx EXCAUSx"
    ),
    6: (
        "M1SL M2SL BOGMBASE TOTRESNS BUSLOANS REALLN NONREVSL WPSFD49207 WPSFD49502 WPSID61 WPSID62 OILPRICEx "
        "PPICMM CPIAUCSL CPIAPPSL CPITRNSL CPIMEDSL CUSR0000SAC CUSR0000SAD CUSR0000SAS CPIULFSL CUSR0000SA0L2 "
        "CUSR0000SA0L5 PCEPI DDURRG3M086SBEA DNDGRG3M086SBEA DSERRG3M086SBEA CES0600000008 CES2000000008 "
        "CES3000000008 DTCOLNVHFNM DTCTHFNM INVEST"
    ),
    7: "NONBORRES",
}
FRED_CODES_202406 = {name: code for code, names in _FRED_GROUPS.items() for name in names.split()}
FRED_CODES_202406.update({"S&P 500": 5, "S&P PE ratio": 5, "S&P div yield": 2})


def read_prices_daily(country: str, raw_dir: Path) -> pd.DataFrame:
    """Calendrier de l'indice local. Les cotations isolées hors séance ne fixent pas un prix de transaction."""
    df = pd.read_csv(raw_dir / FILES[country], index_col=0, parse_dates=True).sort_index()
    sessions = read_benchmark_daily(country, raw_dir).index
    sessions = sessions[(sessions >= df.index.min()) & (sessions <= df.index.max())]
    if sessions.empty or not sessions.is_unique or not df.index.is_unique or not sessions.isin(df.index).all():
        raise ValueError("Les dates de cotation ne couvrent pas toutes les séances de l’indice.")
    df = df.loc[sessions]
    # Ne jamais fabriquer un prix de transaction sur la première séance du mois.
    first = ~sessions.to_period("M").duplicated()
    if (df.isna() & df.notna().cummax()).loc[first].any().any():
        raise ValueError("Cours de transaction manquant après la première cotation d’un titre.")
    return df.ffill()


def read_benchmark_daily(country: str, raw_dir: Path) -> pd.Series:
    df = pd.read_csv(raw_dir / BENCHMARKS[country], index_col=0, parse_dates=True).sort_index()
    return df.iloc[:, 0].ffill()


def transform_fred(values: pd.DataFrame, codes: pd.Series) -> pd.DataFrame:
    """Applique les codes de McCracken et Ng après un report d'au plus un mois des niveaux manquants.

    Formule du code 7 selon l'annexe actualisée de la Fed de Saint-Louis.
    https://files.stlouisfed.org/files/htdocs/econ/mccracken/fred-databases/Appendix_Tables_Update.pdf
    """
    codes = pd.to_numeric(codes.reindex(values.columns), errors="raise")
    bad = ~codes.isin(range(1, 8))
    if bad.any():
        raise ValueError(f"Code de transformation FRED-MD absent ou invalide pour {list(codes.index[bad])}.")
    out = {}
    for name, x in values.ffill(limit=1).items():
        code = codes[name]
        if code in (4, 5, 6):
            x = np.log(x.where(x > 0))
        if code in (2, 5):
            x = x.diff()
        elif code in (3, 6):
            x = x.diff().diff()
        elif code == 7:
            x = x.pct_change(fill_method=None).diff()
        out[name] = x
    return pd.DataFrame(out).replace([np.inf, -np.inf], np.nan)


def read_macro(country: str, raw_dir: Path) -> pd.DataFrame:
    """LCDMA déjà transformée ou FRED-MD en niveaux, à fréquence mensuelle complète."""
    fname, sep = MACRO_FILES[country]
    path = raw_dir / fname
    if country == "usa":
        with path.open(encoding="utf-8-sig") as f:
            sep = ";" if ";" in f.readline() else ","
    df = pd.read_csv(path, sep=sep, index_col=0)
    if country == "usa":
        if str(df.index[0]).strip().lower().rstrip(":") in {"tcode", "transform"}:
            codes = df.iloc[0]
            df = df.iloc[1:]
        else:
            codes = pd.Series(FRED_CODES_202406)
    df.index = pd.to_datetime(df.index).to_period("M").to_timestamp()
    if not df.index.is_unique:
        raise ValueError("Plusieurs lignes économiques décrivent le même mois.")
    df = df.apply(pd.to_numeric, errors="raise").sort_index().asfreq("MS")
    if country == "usa":
        return transform_fred(df, codes)
    return df


def month_start_prices(prices_daily: pd.DataFrame) -> pd.DataFrame:
    """Ancienne convention, pour comparaison uniquement. Le test utilise execution_prices."""
    grid = pd.date_range(prices_daily.index.min().to_period("M").to_timestamp(), prices_daily.index.max(), freq="MS")
    return prices_daily.reindex(prices_daily.index.union(grid)).ffill().loc[grid]


def _months(prices_daily: pd.DataFrame) -> pd.PeriodIndex:
    idx = prices_daily.index
    months = idx.to_period("M")
    if idx.empty or not idx.is_monotonic_increasing or not idx.is_unique:
        raise ValueError("Les séances doivent être distinctes et triées.")
    if not months.unique().equals(pd.period_range(months[0], months[-1], freq="M")):
        raise ValueError("Il manque au moins un mois entier de cotations.")
    return months


def prior_close_prices(prices_daily: pd.DataFrame) -> pd.DataFrame:
    """Dernière clôture du mois t−1, utilisable avant la première séance de t."""
    months = _months(prices_daily)
    result = prices_daily.loc[~months.duplicated(keep="last")].shift(1)
    result.index = months.unique().to_timestamp()
    return result


def execution_prices(prices_daily: pd.DataFrame) -> pd.DataFrame:
    """Première clôture de t, même lorsque le premier jour civil est férié."""
    months = _months(prices_daily)
    result = prices_daily.loc[~months.duplicated()].copy()
    result.index = months.unique().to_timestamp()
    return result


def monthly_returns(prices_monthly: pd.DataFrame) -> pd.DataFrame:
    """Variation relative entre deux lignes consécutives, inscrite à la date d'arrivée."""
    return prices_monthly.pct_change(fill_method=None).iloc[1:]
