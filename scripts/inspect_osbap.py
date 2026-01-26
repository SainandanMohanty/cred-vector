"""Summarize OSBAP and exact CUSIP overlap with local N-PORT holdings."""

import csv
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data/osbap_main_data_2026/main_panel_2026.parquet"
NPORT = ROOT / "data/nport"
OUT = ROOT / "reports/data_feasibility/osbap_pilot_summary.csv"


def main():
    table = pq.read_table(PANEL, columns=["cusip", "date", "cs"])
    data = table.to_pydict()
    osbap_cusips = {str(c).strip().upper() for c in data["cusip"] if c}
    months = {str(d)[:7] for d in data["date"] if d}
    spread_rows = sum(c is not None for c in data["cs"])

    total = valid = matched = 0
    all_cusips = set()
    matched_cusips = set()
    for folder in sorted(NPORT.glob("*_nport")):
        path = folder / "FUND_REPORTED_HOLDING.tsv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["ISSUER_TYPE"] != "CORP" or row["ASSET_CAT"] != "DBT":
                    continue
                total += 1
                cusip = row["ISSUER_CUSIP"].strip().upper()
                if len(cusip) != 9:
                    continue
                valid += 1
                all_cusips.add(cusip)
                if cusip in osbap_cusips:
                    matched += 1
                    matched_cusips.add(cusip)

    metrics = [
        ("osbap_rows", len(data["cusip"])),
        ("osbap_distinct_cusips", len(osbap_cusips)),
        ("osbap_months", len(months)),
        ("osbap_first_month", min(months)),
        ("osbap_last_month", max(months)),
        ("osbap_rows_with_spread", spread_rows),
        ("nport_corporate_debt_rows", total),
        ("nport_rows_with_9char_cusip", valid),
        ("nport_distinct_9char_cusips", len(all_cusips)),
        ("nport_rows_matching_osbap_cusip", matched),
        ("nport_distinct_cusips_matching_osbap", len(matched_cusips)),
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["metric", "value"])
        writer.writerows(metrics)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
