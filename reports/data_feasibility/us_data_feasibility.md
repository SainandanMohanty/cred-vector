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

The script also checks filing timing: 4,598,357 holding rows (13,646 CUSIPs) have at least one nonmissing OSBAP spread dated after the filing. This is a feasibility count, not the number of usable bond-month observations. Exact outcome rows and duplicate/amendment handling still need to be built. The generated counts are in [osbap_pilot_summary.csv](osbap_pilot_summary.csv).

## What this supports

- Testing a CUSIP and date join on a small sample.
- Describing holdings and spreads for matched bonds.
- Building baseline spread models if the date-aligned sample is adequate.

## What remains unproven

- How many matched holdings have a nonmissing spread in the correct month.
- The exact first post-filing bond-month spread observation for each holding.
- Duplicate and amendment handling and issuer-level holdings aggregation.
- Stable issuer mapping and issuer-level holdings aggregation.
- Whether public controls are sufficient for a strong comparison with the embedding model.

## Next step

Create a small bond-month sample keyed by CUSIP and date, retain only spreads observed after the holdings were filed, and report the surviving rows and coverage. Then decide whether to proceed to modeling.

## Reproduce the basic match

With `pyarrow` installed in the project environment:

```bash
python scripts/inspect_osbap.py
```

Raw data is excluded from Git and must be obtained from the linked sources.
