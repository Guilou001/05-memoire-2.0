"""Appliquer les deux fenêtres du protocole horodaté, sans optimisation supplémentaire."""

import argparse
from pathlib import Path
from urllib.request import urlopen

import pandas as pd
from threadpoolctl import threadpool_limits

from memoire2.hors_periode import evaluate, first_release, months, outcomes, protocol, read_records, retrospective
from memoire2.runner import RAW, RESULTS, ROOT
from memoire2.survie import FILE, URL, read_sectors
from memoire2.vintages_us import SOURCE, historical_row


def fresh_inputs(spec, directory):
    """Préserver l'archive d'apprentissage en déposant les deux sources du mois à part."""
    decision = pd.Timestamp.now(tz="America/Toronto").tz_localize(None).to_period("M") + 1
    if decision.to_timestamp() not in months(spec, "prospective"):
        raise ValueError("Mois hors de la fenêtre prospective.")
    if (directory / f"{decision}.json").exists():
        raise FileExistsError(f"La prévision de {decision} est déjà enregistrée.")
    vintage = decision - spec["vintage_lag_months"]
    folder = RAW / "prospectif" / str(decision)
    folder.mkdir(parents=True, exist_ok=True)
    fred, industries = folder / f"{vintage}.csv", folder / FILE
    if not fred.exists():
        with urlopen(f"{SOURCE}monthly/{vintage}-md.csv", timeout=60) as stream:
            content = stream.read()
        historical_row(content, vintage)
        fred.write_bytes(content)
    if not industries.exists():
        with urlopen(URL, timeout=120) as stream:
            content = stream.read()
        temp = industries.with_suffix(".part")
        temp.write_bytes(content)
        end = (decision - spec["price_lag_months"]).end_time
        prices = read_sectors(temp, end=str(end.date()))
        if prices.index.max() < end.normalize() - pd.Timedelta(days=4):
            raise ValueError("Les cours du mois requis sont incomplets.")
        temp.replace(industries)
    return industries, fred


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["historique", "prevoir", "evaluer"])
    parser.add_argument("--secteurs", type=Path, default=RAW / FILE)
    parser.add_argument("--fred", type=Path)
    parser.add_argument(
        "--download", action="store_true", help="Archiver les deux sources du mois pour la prochaine prévision."
    )
    args = parser.parse_args()
    spec = protocol(ROOT / "docs/protocole.json")
    records = RESULTS / "prospectif"
    with threadpool_limits(limits=1):
        if args.mode == "prevoir":
            if args.download:
                args.secteurs, args.fred = fresh_inputs(spec, records)
            if not args.fred:
                parser.error("Joindre le fichier du millésime de FRED-MD par --fred.")
            first_release(RAW, records, args.secteurs, args.fred, spec)
            print("Prévisions enregistrées. L’horodatage doit précéder le mois prévu.")
        else:
            if args.mode == "historique":
                result = retrospective(RAW, spec)
                prefix = "hors_periode"
            else:
                if pd.Timestamp.now(tz="America/Toronto").year < 2030:
                    parser.error("La fenêtre prospective se termine en janvier 2030.")
                pred = read_records(records, spec)
                y = outcomes(read_sectors(args.secteurs, end="2030-01-31"), months(spec, "prospective"))
                result = evaluate(pred, y, spec, "prospective")
                prefix = "prospectif"
            for data, suffix in zip(result, ["", "_mensuel", "_intervalle"], strict=True):
                data.to_csv(
                    RESULTS / "tables" / f"{prefix}{suffix}.csv",
                    index=suffix == "_mensuel",
                    index_label="date" if suffix == "_mensuel" else None,
                )
                print(data.head(2))
