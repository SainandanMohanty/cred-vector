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

The bond-level comparison uses OSBAP bond-month spread `cs` as the outcome and maturity, duration, log market value, and an investment-grade indicator as controls. Each bond receives its issuer's ten PCA scores for that month. Five-fold cross-validation keeps all bonds for an issuer in the same fold. Across 23 monthly cross-sections, mean CV R² is 0.3984 for controls alone and 0.3925 after adding PCA. Mean RMSE is 0.01108 and 0.01114, respectively; mean MAE changes from 0.00532 to 0.00527. PCA therefore does not improve the overall bond-level fit in this comparison. The earlier issuer-level result was a different aggregation and should not be read as this bond-level result.

This remains a within-month cross-sectional comparison, not a future-month forecast. PCA is estimated on each month's full issuer holdings matrix before the supervised folds; although PCA does not use spreads, the embeddings are not estimated within each fold. See [04_pca_with_controls.ipynb](../../notebooks/04_pca_with_controls.ipynb).

## Time-based holdouts

Notebook 04 also evaluates three chronological test windows. Each split fits one PCA basis on training-period holdings and projects test-period issuer holdings into that fixed basis. Test results are pooled across each window.

| Training through | Test months | Model | Test bond-months | RMSE | MAE | OOS R² |
|---|---|---|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | Controls | 31,612 | 0.00916 | 0.00498 | 0.4317 |
| 2024-12 | 2025-01–03 | Controls + fund count | 31,612 | 0.00914 | 0.00499 | 0.4347 |
| 2024-12 | 2025-01–03 | Controls + PCA | 31,612 | 0.00907 | 0.00487 | 0.4436 |
| 2025-03 | 2025-04–06 | Controls | 32,278 | 0.01136 | 0.00557 | 0.4103 |
| 2025-03 | 2025-04–06 | Controls + fund count | 32,278 | 0.01135 | 0.00559 | 0.4115 |
| 2025-03 | 2025-04–06 | Controls + PCA | 32,278 | 0.01127 | 0.00543 | 0.4205 |
| 2025-06 | 2025-07–11 | Controls | 53,567 | 0.00991 | 0.00537 | 0.4145 |
| 2025-06 | 2025-07–11 | Controls + fund count | 53,567 | 0.00987 | 0.00534 | 0.4183 |
| 2025-06 | 2025-07–11 | Controls + PCA | 53,567 | 0.00983 | 0.00526 | 0.4230 |

PCA has the highest OOS R² and lowest RMSE in all three windows, and also the lowest MAE in all three. This is encouraging pilot evidence, not a final claim: the windows come from the same 23-month sample, and the control model uses the same fixed RidgeCV procedure. The analysis is in [04_pca_with_controls.ipynb](../../notebooks/04_pca_with_controls.ipynb).

## Reproduce the basic match

With `pyarrow` installed in the project environment:

```bash
python scripts/inspect_osbap.py
```

Raw data is excluded from Git and must be obtained from the linked sources.
