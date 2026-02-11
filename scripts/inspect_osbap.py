"""Summarize CUSIP overlap and post-filing spread availability."""

import csv
from bisect import bisect_right
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data/osbap_main_data_2026/main_panel_2026.parquet"
NPORT = ROOT / "data/nport"
OUT = ROOT / "reports/data_feasibility/osbap_pilot_summary.csv"


def main():
    data = pq.read_table(PANEL, columns=["cusip", "date", "cs"]).to_pydict()
    outcomes = {}
    for cusip, date, spread in zip(data["cusip"], data["date"], data["cs"]):
        if cusip and date and spread is not None:
            key = str(cusip).strip().upper()
            outcomes.setdefault(key, []).append((str(date)[:10], spread))
    for rows in outcomes.values():
        rows.sort()
    outcome_dates = {key: [date for date, _ in rows] for key, rows in outcomes.items()}

    holding_rows = valid_cusip_rows = matched_rows = post_filing_rows = 0
    all_cusips = set()
    matched_cusips = set()
    post_filing_cusips = set()

    for folder in sorted(NPORT.glob("*_nport")):
        submissions = {}
        with (folder / "SUBMISSION.tsv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                try:
                    submissions[row["ACCESSION_NUMBER"]] = datetime.strptime(
                        row["FILING_DATE"], "%d-%b-%Y"
                    ).date().isoformat()
                except ValueError:
                    continue

        with (folder / "FUND_REPORTED_HOLDING.tsv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["ISSUER_TYPE"] != "CORP" or row["ASSET_CAT"] != "DBT":
                    continue
                holding_rows += 1
                cusip = row["ISSUER_CUSIP"].strip().upper()
                if len(cusip) != 9:
                    continue
                valid_cusip_rows += 1
                all_cusips.add(cusip)
                if cusip not in outcomes:
                    continue
                matched_rows += 1
                matched_cusips.add(cusip)
                filed = submissions.get(row["ACCESSION_NUMBER"])
                dates = outcome_dates[cusip]
                if filed and bisect_right(dates, filed) < len(dates):
                    post_filing_rows += 1
                    post_filing_cusips.add(cusip)

    metrics = [
        ("osbap_rows", len(data["cusip"])),
        ("osbap_distinct_cusips_with_spread", len(outcomes)),
        ("osbap_first_month", min(date for dates in outcome_dates.values() for date in dates)[:7]),
        ("osbap_last_month", max(date for dates in outcome_dates.values() for date in dates)[:7]),
        ("nport_corporate_debt_rows", holding_rows),
        ("nport_rows_with_9char_cusip", valid_cusip_rows),
        ("nport_distinct_9char_cusips", len(all_cusips)),
        ("nport_rows_matching_osbap_cusip", matched_rows),
        ("nport_distinct_cusips_matching_osbap", len(matched_cusips)),
        ("rows_with_nonmissing_spread_after_filing", post_filing_rows),
        ("cusips_with_nonmissing_spread_after_filing", len(post_filing_cusips)),
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["metric", "value"])
        writer.writerows(metrics)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
