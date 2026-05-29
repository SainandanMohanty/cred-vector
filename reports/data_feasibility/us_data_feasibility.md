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

The first post-filing spread join is implemented, but its row counts include amended filings. Across the eight quarters, 98,320 `(SERIES_ID, REPORT_DATE)` groups have a usable series ID; 772 groups have multiple filings (761 have two, 11 have three). Another 5,462 accessions lack a series ID in `FUND_REPORTED_INFO`.

For a point-in-time study, keep the most recently filed version of each series/report-date that was available by the OSBAP outcome date. Do not select the latest amendment globally, because that can use information filed after the outcome. `IS_LAST_FILING` means the fund expects this to be its final N-PORT filing; it is not an amendment marker. Series-missing records need separate review before issuer aggregation.

After applying this as-of deduplication rule, aggregate the reported portfolio percentage by fund series and issuer. Then recheck the sample counts before modeling.

## First issuer-level panel

The pilot builder applies that as-of rule for OSBAP outcome months from 2024-01 through 2025-11. For each outcome month and series, it selects the latest report date with a filing strictly before the outcome date, then sums N-PORT `PERCENTAGE` by six-character issuer CUSIP. OSBAP issuer-month `cs` is the simple mean across bonds with a nonmissing spread.

The resulting local panel has 7,724,290 series-issuer-month rows, 2,421 series, 3,272 issuers, and 23 months. It is saved as `data/interim/issuer_month_panel.csv.gz` and excluded from Git.

### Exposure check

The builder now preserves reported `PERCENTAGE` values exactly. It does not recompute outliers. Negative values can represent short positions, and large values can reflect leverage. A September 2024 filing contains percentages later changed by an amendment; the as-of panel uses the original values until that amendment was filed, then uses the amended filing. Flag these records for review rather than silently replacing them.

Other pilot choices: series without `SERIES_ID` are excluded; amendments are selected as-of outcome month; issuer identity uses the six-character CUSIP prefix; and issuer spread is an unweighted mean across bonds. Review flagged source values and compare coverage before fitting models.

## First baseline

A simple OLS baseline compares a time trend with a time trend plus log fund-series count. It trains on 2024-01–2025-06 and tests on 2025-07–2025-11 (45,366 training and 12,528 test issuer-month rows). The ownership-count feature did not improve the holdout results: RMSE was 0.018419 for time-only and 0.018429 with fund count; OOS R² versus the training-mean benchmark was 0.0120 and 0.0109, respectively.

This is an initial benchmark, not evidence that embeddings cannot help. It uses only one ownership feature, no issuer or bond controls, and a short test window. Results are in [baseline_summary.csv](results/baseline_summary.csv). The analysis is in [01_ownership_baseline.ipynb](../../notebooks/01_ownership_baseline.ipynb).

## Holdings matrix diagnostic

The matched as-of panel contains 7,724,290 observed fund-series/issuer/month pairs across 23 months. The possible cross-product is 122,817,400 pairs, so observed density is 6.29%. Monthly coverage averages 2,117 fund series and 2,517 issuers. This is sparse but usable for a PCA pilot; absent pairs should be represented as zero only after confirming the panel universe and coverage rules. See [02_holdings_matrix_diagnostic.ipynb](../../notebooks/02_holdings_matrix_diagnostic.ipynb).

Build it with:

```bash
python scripts/build_issuer_panel.py
```

## PCA pilot

The monthly pilot now runs on all 23 months. Average cross-sectional five-fold results are:

| Sensitivity | Features | Mean RMSE | Mean MAE | Mean CV R² |
|---|---|---:|---:|---:|
| As filed | Log fund count | 0.01975 | 0.01231 | 0.0005 |
| As filed | Ten PCA components | 0.01889 | 0.01103 | 0.0873 |
| Exclude three confirmed bad positions | Log fund count | 0.01975 | 0.01231 | 0.0005 |
| Exclude three confirmed bad positions | Ten PCA components | 0.01890 | 0.01103 | 0.0871 |

The PCA result is nearly unchanged when the three confirmed erroneous issuer positions are set to zero in the three affected pre-amendment months. This sensitivity check does not alter the main as-filed panel. These are cross-sectional folds within each month, with PCA fit on that month's holdings matrix before the folds, so they are not future-month forecasts. Treat this as an explanatory result, not a final predictive claim. See [03_pca_embedding_pilot.ipynb](../../notebooks/03_pca_embedding_pilot.ipynb).

## Bond-level PCA comparison

The bond-level comparison uses OSBAP bond-month spread `cs` as the outcome. Controls include maturity, duration, log market value, the public investment-grade flag, convexity, and the callable indicator. Five-fold cross-validation keeps all bonds for an issuer in the same fold. With ten PCA scores, mean CV R² is 0.4052 for controls alone and 0.3969 after adding PCA. With 64 scores, mean CV R² is 0.3828, below both controls alone and a 64-feature random placebo (0.3852). The ten-score model also has lower mean RMSE than the 64-score model (0.01110 versus 0.01122). PCA therefore does not improve this monthly cross-validation benchmark.

This remains a within-month cross-sectional comparison, not a future-month forecast. PCA is estimated on each month's full issuer holdings matrix before the supervised folds; although PCA does not use spreads, the embeddings are not estimated within each fold. See [04_pca_with_controls.ipynb](../../notebooks/04_pca_with_controls.ipynb).

## Time-based holdouts

Notebook 04 also evaluates three chronological test windows. Each split fits one PCA basis on training-period holdings and projects test-period issuer holdings into that fixed basis. It compares controls, fund count, ten PCA scores, 64 PCA scores, and a 64-feature random placebo. Test results are pooled across each window. All models use the same expanded bond controls listed above.

| Training through | Test months | Model | Test bond-months | RMSE | MAE | OOS R² |
|---|---|---|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | Controls | 31,612 | 0.00910 | 0.00482 | 0.4391 |
| 2024-12 | 2025-01–03 | Controls + fund count | 31,612 | 0.00908 | 0.00483 | 0.4420 |
| 2024-12 | 2025-01–03 | Controls + 10 PCA | 31,612 | 0.00902 | 0.00473 | 0.4489 |
| 2024-12 | 2025-01–03 | Controls + 64 PCA | 31,612 | 0.00825 | 0.00453 | 0.5390 |
| 2024-12 | 2025-01–03 | Controls + random 64 | 31,612 | 0.00912 | 0.00486 | 0.4371 |
| 2025-03 | 2025-04–06 | Controls | 32,278 | 0.01132 | 0.00539 | 0.4150 |
| 2025-03 | 2025-04–06 | Controls + fund count | 32,278 | 0.01131 | 0.00542 | 0.4163 |
| 2025-03 | 2025-04–06 | Controls + 10 PCA | 32,278 | 0.01123 | 0.00528 | 0.4237 |
| 2025-03 | 2025-04–06 | Controls + 64 PCA | 32,278 | 0.01032 | 0.00497 | 0.5140 |
| 2025-03 | 2025-04–06 | Controls + random 64 | 32,278 | 0.01133 | 0.00542 | 0.4140 |
| 2025-06 | 2025-07–11 | Controls | 53,567 | 0.00985 | 0.00522 | 0.4214 |
| 2025-06 | 2025-07–11 | Controls + fund count | 53,567 | 0.00982 | 0.00519 | 0.4250 |
| 2025-06 | 2025-07–11 | Controls + 10 PCA | 53,567 | 0.00979 | 0.00514 | 0.4284 |
| 2025-06 | 2025-07–11 | Controls + 64 PCA | 53,567 | 0.00897 | 0.00481 | 0.5203 |
| 2025-06 | 2025-07–11 | Controls + random 64 | 53,567 | 0.00985 | 0.00523 | 0.4206 |

The 64-component model beats the 10-component model and random placebo in all three chronological windows. However, the monthly grouped CV result is weaker and slightly worse than the placebo. These validation designs differ: CV fits PCA separately within each month, while each time split fits PCA once on stacked training-period issuer-month rows and projects the test period into that fixed basis. Treat the chronological result as promising but sensitive to the embedding construction and validation design, not as a settled general result. The analysis is in [04_pca_with_controls.ipynb](../../notebooks/04_pca_with_controls.ipynb).

## Reproduce the basic match

With `pyarrow` installed in the project environment:

```bash
python scripts/inspect_osbap.py
```

Raw data is excluded from Git and must be obtained from the linked sources.
