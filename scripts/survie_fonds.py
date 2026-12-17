"""Mesure le renouvellement des symboles d’actions dans deux FNB d’iShares."""

import argparse
import hashlib

import pandas as pd

from memoire2.runner import RAW, RESULTS
from memoire2.survie_fonds import FUNDS, REFERENCE, holdings, summarize

DIGEST = "b889d6c772ac2a5ce13fb35a81b8dad08b7a4adbf53aaedc791470ff45a61609"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Télécharger les compositions manquantes.")
    parser.add_argument("--new-vintage", action="store_true", help="Autoriser les relevés révisés.")
    args = parser.parse_args()
    RAW.mkdir(exist_ok=True, parents=True)
    # Dernière séance américaine de chaque année, puis dernier mois de la simulation.
    dates = pd.date_range("2007-12-01", "2023-12-31", freq="BYE").strftime("%Y%m%d")
    records = []
    for symbol in FUNDS:
        reference = holdings(symbol, REFERENCE, download=args.download)
        for date in [*dates, REFERENCE]:
            table = holdings(symbol, date, download=args.download)
            records.append(summarize(symbol, date, table, reference))
    result = pd.DataFrame(records)
    digest = hashlib.sha256("".join(result.sha256).encode("ascii")).hexdigest()
    if digest != DIGEST and not args.new_vintage:
        raise ValueError("Relevés iShares modifiés. Pour les tester séparément, ajouter --new-vintage.")
    dest = RESULTS / "essai" if args.new_vintage else RESULTS / "tables"
    dest.mkdir(parents=True, exist_ok=True)
    result.to_csv(dest / "survie_fonds.csv", index=False)
    print(result.drop(columns="sha256").to_string(index=False, float_format="{:.4f}".format))


if __name__ == "__main__":
    main()
