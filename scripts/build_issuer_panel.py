"""Build an as-of issuer holdings and spread panel from local pilot data."""

import csv
import gzip
import argparse
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
NPORT = ROOT / "data/nport"
OSBAP = ROOT / "data/osbap_main_data_2026/main_panel_2026.parquet"
OUT = ROOT / "data/interim/issuer_month_panel.csv.gz"


def parse_date(value):
    return datetime.strptime(value, "%d-%b-%Y").date()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exclude-pair", action="append", default=[], metavar="ACCESSION:CUSIP")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    excluded = {tuple(value.split(":", 1)) for value in args.exclude_pair}

    panel = pq.read_table(OSBAP, columns=["date", "cs", "issuer_cusip"]).to_pydict()
    spreads = defaultdict(list)
    # Use a consistent six-year OSBAP outcome window; earlier N-PORT filings
    # remain available for the January 2020 as-of holdings snapshot.
    months = sorted({str(d)[:10] for d in panel["date"] if d and str(d)[:4] >= "2020"})
    for date, issuer, spread in zip(panel["date"], panel["issuer_cusip"], panel["cs"]):
        if date and issuer and spread is not None:
            spreads[(str(date)[:10], str(issuer).strip())].append(float(spread))

    filings = []
    series_by_accession = {}
    folders = sorted(NPORT.glob("*_nport"))
    for folder in folders:
        submissions = {}
        with (folder / "SUBMISSION.tsv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                try:
                    submissions[row["ACCESSION_NUMBER"]] = (
                        parse_date(row["FILING_DATE"]), parse_date(row["REPORT_DATE"])
                    )
                except ValueError:
                    continue
        with (folder / "FUND_REPORTED_INFO.tsv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                series = row.get("SERIES_ID", "").strip()
                accession = row["ACCESSION_NUMBER"]
                if series and accession in submissions:
                    filed, report = submissions[accession]
                    series_by_accession[accession] = series
                    filings.append((series, report, filed, accession))

    # Keep the latest report available at each outcome date for each fund series.
    selected = {}
    for month in months:
        outcome = datetime.strptime(month, "%Y-%m-%d").date()
        for series, report, filed, accession in filings:
            if filed >= outcome or report > outcome:
                continue
            key = (month, series)
            candidate = (report, filed, accession)
            if key not in selected or candidate[:2] > selected[key][:2]:
                selected[key] = candidate

    outcomes_by_accession = defaultdict(list)
    for (month, series), (_, _, accession) in selected.items():
        outcomes_by_accession[accession].append((month, series))

    exposures = defaultdict(float)
    for folder in folders:
        with (folder / "FUND_REPORTED_HOLDING.tsv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row.get("ISSUER_TYPE") != "CORP" or row.get("ASSET_CAT") != "DBT":
                    continue
                accession = row["ACCESSION_NUMBER"]
                cusip = row.get("ISSUER_CUSIP", "").strip()
                if len(cusip) != 9 or accession not in outcomes_by_accession:
                    continue
                if (accession, cusip) in excluded:
                    continue
                try:
                    percentage = float(row.get("PERCENTAGE", ""))
                except ValueError:
                    continue
                issuer = cusip[:6]
                for month, series in outcomes_by_accession[accession]:
                    exposures[(month, series, issuer)] += percentage

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.out, "wt", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["date", "series_id", "issuer_cusip", "portfolio_percentage", "mean_cs", "bond_count"])
        for (month, series, issuer), percentage in sorted(exposures.items()):
            bond_spreads = spreads.get((month, issuer), [])
            if bond_spreads:
                writer.writerow([
                    month, series, issuer, percentage,
                    sum(bond_spreads) / len(bond_spreads), len(bond_spreads),
                ])
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
