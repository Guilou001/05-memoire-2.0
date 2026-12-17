"""Mesure le renouvellement des symboles d’actions dans deux FNB d’iShares."""

from __future__ import annotations

import csv
import hashlib
import io
import time
import urllib.request
from pathlib import Path

import pandas as pd

from memoire2.runner import RAW

FUNDS = {"EWC": (239615, "iShares MSCI Canada ETF"), "IVV": (239726, "iShares Core S&P 500 ETF")}
LINK = (
    "https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document?"
    "appType=PRODUCT_PAGE&appSubType=ISHARES&targetSite=us-ishares&locale=en_US&portfolioId={}"
    "&userType=individual&asOfDate={}&component=holdings"
)
REFERENCE = "20240430"


def holdings(fund: str, date: str, *, download: bool = False, root: Path = RAW) -> pd.DataFrame:
    """Isole les lignes d’actions. La date de l’archive doit être celle de la demande."""
    number, name = FUNDS[fund]
    path = root / f"survie_{fund}_{date}.csv"
    if download and not path.exists():
        time.sleep(0.6)
        with urllib.request.urlopen(LINK.format(number, date), timeout=45) as resp:
            body = resp.read()
    else:
        body = path.read_bytes()
    stream = io.StringIO(body.decode("utf-8-sig"))
    meta = csv.reader(stream)
    when = pd.Timestamp(date)
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    stamp = f"{months[when.month - 1]} {when.day:02d}, {when.year}"
    if next(meta) != [name] or next(meta) != ["Fund Holdings as of", stamp]:
        raise ValueError(f"Vérifier le fonds et la date du relevé de {fund} au {date}.")
    for row in meta:
        if not row:
            break
    table = pd.DataFrame(record for record in csv.DictReader(stream) if record["Asset Class"] == "Equity")
    if table.empty:
        raise ValueError("Aucune ligne d'actions.")
    table["Ticker"] = table["Ticker"].fillna("").str.strip()
    table["valeur"] = pd.to_numeric(table["Market Value"].str.replace(",", "", regex=False))
    if table.valeur.isna().any() or (table.valeur < 0).any() or table.valeur.sum() <= 0:
        raise ValueError("Valeurs marchandes des actions invalides.")
    table.attrs["sha256"] = hashlib.sha256(body).hexdigest()
    if download and not path.exists():
        path.write_bytes(body)
    return table


def summarize(fund: str, date: str, old: pd.DataFrame, final: pd.DataFrame) -> dict:
    """Une absence dans la composition finale se mesure par symbole, sans attribuer une cause."""
    if final.Ticker.duplicated().any() or final.Ticker.isin(["", "-"]).any():
        raise ValueError("Les symboles de la composition finale doivent être exploitables et distincts.")
    unknown = old.Ticker.isin(["", "-"]) | old.Ticker.duplicated(keep=False)
    absent = ~old.Ticker.isin(final.Ticker) & ~unknown
    return {
        "fonds": fund,
        "date": pd.Timestamp(date),
        "reference": pd.Timestamp(REFERENCE),
        "lignes_actions": len(old),
        "symboles_ambigus": int(unknown.sum()),
        "symboles_absents": int(absent.sum()),
        "poids_absents": old.valeur[absent].sum() / old.valeur.sum(),
        "poids_ambigus": old.valeur[unknown].sum() / old.valeur.sum(),
        "sha256": old.attrs["sha256"],
    }
