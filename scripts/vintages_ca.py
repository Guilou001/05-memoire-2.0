"""Comparer sur 50 titres les six indicateurs canadiens disponibles dans leurs éditions successives."""

import argparse
import hashlib

from threadpoolctl import threadpool_limits

from memoire2.experience import compare
from memoire2.runner import RAW, RESULTS
from memoire2.vintages_ca import TABLES, check_inputs, download_ca, load_canada

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Récupérer les deux tableaux de Statistique Canada.")
    args = parser.parse_args()
    directory = RAW / "temps_reel"
    if args.download:
        download_ca(directory)
    for code in TABLES:
        with (directory / f"{code}.zip").open("rb") as f:
            print(code, hashlib.file_digest(f, "sha256").hexdigest())
    panels, calendar = load_canada(directory)
    check_inputs(panels)
    for k, v in panels.items():
        print(k, hashlib.sha256(v.to_csv(float_format="%.10f").encode()).hexdigest())
    with threadpool_limits(limits=1):
        compare(RAW, RESULTS / "tables", "canada", panels, calendar, "2020-01-01")
