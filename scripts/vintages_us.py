"""Comparer Extra Trees sur les mêmes actions américaines, à millésimes distincts."""

from __future__ import annotations

import argparse
from pathlib import Path

from threadpoolctl import threadpool_limits

from memoire2.experience import compare
from memoire2.vintages_us import download_vintages, historical_calendar, load_vintages

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "tables"


def run(raw_dir: Path = RAW, out: Path = OUT) -> None:
    vintages, calendar = load_vintages(raw_dir)
    compare(raw_dir, out, "usa", vintages, calendar, "2008-01-01")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Récupérer les fichiers de la Fed au besoin.")
    parser.add_argument(
        "--calendar", action="store_true", help="Inclure les retards de publication jusqu’en juin 2026."
    )
    args = parser.parse_args()
    if args.download:
        download_vintages(RAW, end="2026-06" if args.calendar else "2024-04")
    with threadpool_limits(limits=1):
        run()
    if args.calendar:
        historical_calendar(RAW, start="2024-05").to_csv(OUT / "vintages_us_calendrier_suite.csv")
