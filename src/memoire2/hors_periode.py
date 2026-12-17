"""Comparaison sectorielle fixée le 16 décembre 2026. Les prévisions et les réalisations sont séparées."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from memoire2.data import execution_prices
from memoire2.metrics import cagr_monthly
from memoire2.models import model_zoo
from memoire2.panel import characteristics, rank_normalize
from memoire2.portfolio import long_short_returns
from memoire2.survie import FILE, read_sectors
from memoire2.vintages_us import COLUMNS, historical_row, load_historical

SPEC_HASH = "5d6193663aa4c10661ae2602cf1e2ba448acd24481fbd00d5cb8b8dd283a382d"
VERSIONS = ("prix", "historique")


def protocol(path: Path) -> dict:
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != SPEC_HASH:
        raise ValueError("Le fichier de spécification ne correspond pas à la version enregistrée.")
    spec = json.loads(content)
    if spec["series"] != list(COLUMNS) or spec["macro_series"] != len(COLUMNS):
        raise ValueError("La liste des indicateurs diffère du protocole.")
    return spec


def months(spec, window):
    return pd.date_range(*spec[window], freq="MS", name="date")


def signals(prices: pd.DataFrame, dates: pd.DatetimeIndex, spec: dict, *, original_precision=False):
    """Décaler de trois mois des variables arrêtées par construction à la clôture de t−1."""
    lag = spec["price_lag_months"]
    cutoff = dates.max() - pd.DateOffset(months=lag - 1)
    history = prices.loc[prices.index < cutoff].copy()
    if history.empty or history.index[-1] < cutoff - pd.Timedelta(days=5):
        raise ValueError("Le dernier mois de caractéristiques est incomplet.")
    # La dernière ligne sert uniquement à créer l'étiquette du mois suivant.
    # Elle est décalée par prior_close_prices et ne contribue à aucune statistique.
    history.loc[cutoff] = history.iloc[-1]
    blocks = {}
    for key, series in characteristics(history).items():
        if original_precision and key == "maxret_1m":
            # Un centième de point de pourcentage dans la table sectorielle.
            series = series.round(4)
        ranked = rank_normalize(series)
        ranked.index = ranked.index + pd.DateOffset(months=lag - 1)
        blocks[key] = ranked.reindex(dates).stack()
    frame = pd.DataFrame(blocks).sort_index()
    frame.index.names = ["date", "ticker"]
    if len(frame) != len(dates) * spec["n_sectors"] or not np.isfinite(frame.to_numpy()).all():
        raise ValueError("Historique sectoriel incomplet.")
    return frame


def outcomes(prices, dates):
    """Rendements des premières clôtures. La dernière sortie doit être observée."""
    p = execution_prices(prices)
    y = (p.shift(-1) / p - 1).reindex(dates).sort_index(axis=1)
    if not np.isfinite(y.to_numpy()).all():
        raise ValueError("Toutes les sorties ne sont pas encore disponibles.")
    return y


def designs(x, macro):
    joined = x.join(macro, on="date", validate="many_to_one")
    if joined.isna().any().any():
        raise ValueError("Millésime indisponible pour au moins une prévision.")
    return {"prix": x, "historique": joined}


def fit_locked(raw: Path, spec: dict, *, original_precision=False):
    """Les deux ajustements s'arrêtent au même mois, indépendamment de la fenêtre évaluée."""
    source = raw / FILE
    if hashlib.sha256(source.read_bytes()).hexdigest() != spec["industry_zip_sha256"]:
        raise ValueError("Pour l’apprentissage, conserver l’archive sectorielle d’octobre 2026.")
    dates = months(spec, "train")
    prices = read_sectors(source, end="2024-05-01")
    x = signals(prices, dates, spec, original_precision=original_precision)
    y = outcomes(prices, dates).stack().reindex(x.index)
    macro = load_historical(raw, *spec["train"])
    models = {}
    for name, frame in designs(x, macro).items():
        est = model_zoo(spec["seed"])[spec["model"]].set_params(
            est__n_estimators=spec["n_estimators"],
            est__min_samples_leaf=spec["min_samples_leaf"],
            est__max_features=spec["max_features"],
            est__n_jobs=1,
        )
        models[name] = est.fit(frame, y.to_numpy())
    return models


def forecast(fitted, x, macro):
    return {
        key: pd.Series(fitted[key].predict(data), index=x.index).unstack("ticker")
        for key, data in designs(x, macro).items()
    }


def paired_interval(difference, spec):
    """Écarts moyens mensuels, noyau de Bartlett et absence de correction de petite taille."""
    diff = np.asarray(difference, dtype=float)
    n = len(diff)
    lags = spec["hac_lags"]
    if diff.ndim != 1 or n <= lags or not np.isfinite(diff).all():
        raise ValueError("Il faut une observation complète par mois et plus de mois que de retards.")
    e = diff - diff.mean()
    cov = e @ e + 2 * sum((1 - j / (lags + 1)) * (e[j:] @ e[:-j]) for j in range(1, lags + 1))
    se = np.sqrt(max(0.0, cov)) / n
    return {
        "gain_mse": diff.mean(),
        "se": se,
        "borne_inf": diff.mean() - spec["critical"] * se,
        "borne_sup": diff.mean() + spec["critical"] * se,
        "mois_gain": int(np.sum(diff > 0)),
    }


def evaluate(predictions, y, spec, window):
    if not y.index.equals(months(spec, window)) or y.shape[1] != spec["n_sectors"] or not y.columns.is_unique:
        raise ValueError("La fenêtre ou l’univers diffère du protocole.")
    if not np.isfinite(y.to_numpy()).all():
        raise ValueError("Une réalisation manque.")
    by_month = pd.DataFrame(index=y.index)
    by_month["denominateur"] = (y**2).mean(axis=1)
    summary = []
    for name in VERSIONS:
        p = predictions[name]
        if not p.index.equals(y.index) or not p.columns.equals(y.columns) or not np.isfinite(p.to_numpy()).all():
            raise ValueError("Les prévisions doivent couvrir tous les secteurs et tous les mois.")
        series = long_short_returns(p, y, quantile=spec["quantile"], fee=spec["fee"])
        by_month["mse_" + name] = ((p - y) ** 2).mean(axis=1)
        by_month = by_month.join(series.add_suffix("_" + name))
        summary.append(
            dict(
                variante=name,
                mois=len(y),
                secteurs=len(y.columns),
                r2=1 - by_month["mse_" + name].sum() / by_month.denominateur.sum(),
                cagr_brut=cagr_monthly(series.gross),
                cagr_net=cagr_monthly(series.net),
            )
        )
    by_month["gain_mse"] = by_month.mse_prix - by_month.mse_historique
    return pd.DataFrame(summary), by_month, pd.DataFrame([paired_interval(by_month.gain_mse, spec)])


def retrospective(raw, spec, *, original_precision=False):
    fitted = fit_locked(raw, spec, original_precision=original_precision)
    dates = months(spec, "historical")
    macro = load_historical(raw, *spec["historical"])
    prices = read_sectors(raw / FILE, end="2026-07-01")
    predictions = forecast(fitted, signals(prices, dates, spec, original_precision=original_precision), macro)
    return evaluate(predictions, outcomes(prices, dates), spec, "historical")


def validate_date(date, issued, spec):
    if date not in months(spec, "prospective"):
        raise ValueError("Mois hors de la fenêtre prospective.")
    if not date - pd.DateOffset(months=1) <= issued < date:
        raise ValueError("Enregistrer la prévision pendant le mois précédent.")


def record(directory: Path, date, predictions, hashes, spec):
    """Écriture exclusive d’un mois. L’horodatage externe du dépôt reste nécessaire."""
    if set(predictions) != set(VERSIONS) or not predictions["prix"].columns.equals(predictions["historique"].columns):
        raise ValueError("Les deux versions doivent prévoir exactement les mêmes secteurs.")
    if not all(
        p.shape == (1, spec["n_sectors"])
        and p.index[0] == date
        and p.columns.is_unique
        and np.isfinite(p.to_numpy()).all()
        for p in predictions.values()
    ):
        raise ValueError("Prévision prospective incomplète.")
    issued = pd.Timestamp.now(tz="America/Toronto").tz_localize(None)
    validate_date(date, issued, spec)
    body = {
        "decision": str(date.date()),
        "creation_toronto": issued.isoformat(),
        "protocole": SPEC_HASH,
        **hashes,
        "previsions": {k: predictions[k].iloc[0].to_dict() for k in VERSIONS},
    }
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / f"{date:%Y-%m}.json").open("x") as f:
        json.dump(body, f, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)
        f.write("\n")


def first_release(raw: Path, directory: Path, sectors: Path, fred: Path, spec):
    """Prévoit le mois suivant à partir des fichiers disponibles aujourd'hui."""
    date = pd.Timestamp.now(tz="America/Toronto").tz_localize(None).to_period("M").to_timestamp() + pd.DateOffset(
        months=1
    )
    dates = pd.DatetimeIndex([date], name="date")
    vintage = date.to_period("M") - spec["vintage_lag_months"]
    content = fred.read_bytes()
    macro = historical_row(content, vintage)
    prices = read_sectors(
        sectors, end=str((date - pd.DateOffset(months=spec["price_lag_months"] - 1) - pd.Timedelta(days=1)).date())
    )
    hashes = {
        "sha256_french": hashlib.sha256(sectors.read_bytes()).hexdigest(),
        "sha256_fred": hashlib.sha256(content).hexdigest(),
        "millesime": str(vintage),
        "derniere_seance": str(prices.index.max().date()),
    }
    record(directory, date, forecast(fit_locked(raw, spec), signals(prices, dates, spec), macro), hashes, spec)


def read_records(directory, spec):
    """Refuse une fenêtre partielle ou une déclaration tardive même si les prix existent."""
    rows = {k: [] for k in VERSIONS}
    dates = months(spec, "prospective")
    sectors = None
    for date in dates:
        row = json.loads((directory / f"{date:%Y-%m}.json").read_text())
        validate_date(date, pd.Timestamp(row["creation_toronto"]), spec)
        if row["protocole"] != SPEC_HASH or pd.Timestamp(row["decision"]) != date:
            raise ValueError("Mois ou empreinte du protocole invalide.")
        if row["millesime"] != str(date.to_period("M") - spec["vintage_lag_months"]):
            raise ValueError("Millésime incompatible avec la date de formation.")
        if pd.Timestamp(row["derniere_seance"]).to_period("M") != date.to_period("M") - spec["price_lag_months"]:
            raise ValueError("Mois sectoriel incompatible avec la date de formation.")
        for source in ("sha256_fred", "sha256_french"):
            if not re.fullmatch("[0-9a-f]{64}", row.get(source, "")):
                raise ValueError("Empreinte de source absente ou illisible.")
        if set(row["previsions"]) != set(VERSIONS):
            raise ValueError("Deux versions sont nécessaires chaque mois.")
        for k in VERSIONS:
            values = row["previsions"][k]
            if sectors is None:
                sectors = set(values)
            if set(values) != sectors or len(values) != spec["n_sectors"]:
                raise ValueError("Les secteurs prévus changent dans la fenêtre prospective.")
            if not np.isfinite(list(values.values())).all():
                raise ValueError("Prévision manquante ou invalide.")
            rows[k].append(values)
    return {k: pd.DataFrame(v, index=dates).sort_index(axis=1) for k, v in rows.items()}
