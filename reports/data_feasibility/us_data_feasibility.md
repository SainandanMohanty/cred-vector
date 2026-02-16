# US data feasibility

## Decision

**Proceed with a small pilot.** The public data has a promising bond identifier overlap, but the usable point-in-time sample has not been measured. Do not treat the current counts as model results.

## Sources checked

| Source | What it provides | Pilot coverage |
|---|---|---|
| [SEC Form N-PORT](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets) | Fund holdings, report dates, filing dates, CUSIPs | Eight extracted quarters: 2024 Q1–2025 Q4 |
| [OSBAP monthly panel](https://openbondassetpricing.com/data/) | Bond CUSIP, month-end date, credit spread `cs` | 2002-08 through 2025-11; 1,950,002 bond-months |

OSBAP defines `cs` as yield minus the maturity-matched Treasury yield. Its public release omits some licensed issuer and rating fields.

## What matched

For N-PORT holdings classified `ISSUER_TYPE=CORP` and `ASSET_CAT=DBT`:

| Measure | Count |
|---|---:|
| N-PORT corporate debt holding rows | 7,107,507 |
| Rows with a 9-character CUSIP | 6,936,044 |
| Rows whose CUSIP has an OSBAP spread observation | 5,065,089 (73.0% of valid-CUSIP rows) |
| Distinct matched CUSIPs | 15,510 |

The script selects the first nonmissing OSBAP spread month-end strictly after each filing date. This yields 4,598,357 holding rows (66.3% of valid-CUSIP rows) across 13,646 distinct CUSIPs. A 20-row example is written locally to `data/interim/date_aligned_sample.csv` (ignored by Git). These are filing/holding rows, so repeated fund holdings and amendments remain; they are not yet unique bond-month observations.

Generated aggregate counts are in [osbap_pilot_summary.csv](osbap_pilot_summary.csv).

## What this supports

- Testing a CUSIP and date join on a small sample.
- Describing holdings and spreads for matched bonds.
- Building baseline spread models if the date-aligned sample is adequate.

## What remains unproven

- How many matched holdings have a nonmissing spread in the correct month.
- Deduplicating amendments and deciding whether to aggregate positions by fund, issuer, and month.
- Issuer-level holdings aggregation.
- Stable issuer mapping and issuer-level holdings aggregation.
- Whether public controls are sufficient for a strong comparison with the embedding model.

## Next step

The first post-filing spread join is now implemented. Next, inspect repeated accessions and define a deduplication rule, then aggregate fund positions to issuers before deciding whether to proceed to modeling.

## Reproduce the basic match

With `pyarrow` installed in the project environment:

```bash
python scripts/inspect_osbap.py
```

Raw data is excluded from Git and must be obtained from the linked sources.
