# US data feasibility

## Decision

**The extended public data supports continued model development.** The point-in-time panel now covers 71 months from January 2020 through November 2025. The PCA findings are mixed across validation designs and remain provisional.

## Sources checked

| Source | What it provides | Pilot coverage |
|---|---|---|
| [SEC Form N-PORT](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets) | Fund holdings, report dates, filing dates, CUSIPs | 25 consecutive extracted quarters: 2019 Q4–2025 Q4 |
| [OSBAP monthly panel](https://openbondassetpricing.com/data/) | Bond CUSIP, month-end date, credit spread `cs` | 2002-08 through 2025-11; 1,950,002 bond-months |

OSBAP defines `cs` as yield minus the maturity-matched Treasury yield. Its public release omits some licensed issuer and rating fields.

## Panel construction

The panel uses corporate debt holdings with a valid nine-character issuer CUSIP, maps holdings to the six-character issuer prefix, and joins the next available OSBAP issuer-month spread after each filing date. Amendments are selected as of each outcome month. The panel and notebooks below report the usable counts after applying this rule.

## Expanded issuer-level panel

The builder applies that as-of rule for OSBAP outcome months from 2020-01 through 2025-11. For each outcome month and series, it selects the latest report date with a filing strictly before the outcome date, then sums N-PORT `PERCENTAGE` by six-character issuer CUSIP. OSBAP issuer-month `cs` is the simple mean across bonds with a nonmissing spread.

The resulting local panel has 25,162,240 series-issuer-month rows across 71 months, with 3,147 distinct series and 4,249 distinct issuers. It is saved as `data/interim/issuer_month_panel.csv.gz` and excluded from Git.

### Exposure check

The builder now preserves reported `PERCENTAGE` values exactly. It does not recompute outliers. Negative values can represent short positions, and large values can reflect leverage. A September 2024 filing contains percentages later changed by an amendment; the as-of panel uses the original values until that amendment was filed, then uses the amended filing. Flag these records for review rather than silently replacing them.

Other pilot choices: series without `SERIES_ID` are excluded; amendments are selected as-of outcome month; issuer identity uses the six-character CUSIP prefix; and issuer spread is an unweighted mean across bonds. Review flagged source values and compare coverage before fitting models.

## First baseline

A simple OLS baseline compares a time trend with a time trend plus log fund-series count. It trains on 2020-01–2025-06 (161,442 issuer-month rows) and tests on 2025-07–2025-11 (12,584 rows). The ownership-count feature did not improve the holdout: RMSE was 0.018638 for time-only and 0.018814 with fund count; OOS R² versus the training-mean benchmark was 0.2266 and 0.2119, respectively.

This is an initial benchmark, not evidence that embeddings cannot help. It uses only one ownership feature, no issuer or bond controls, and a short test window. Results are in [baseline_summary.csv](results/baseline_summary.csv). The analysis is in [01_ownership_baseline.ipynb](../../notebooks/01_ownership_baseline.ipynb).

## Holdings matrix diagnostic

The matched as-of panel contains 25,162,240 observed fund-series/issuer/month pairs. The possible monthly fund-by-issuer cross-product is 431,482,500 pairs, so observed density is 5.83%. Monthly coverage averages 2,474 fund series and 2,451 issuers. This is sparse but usable for PCA; absent pairs are represented as zero within each monthly matrix. See [02_holdings_matrix_diagnostic.ipynb](../../notebooks/02_holdings_matrix_diagnostic.ipynb).

Build it with:

```bash
python scripts/build_issuer_panel.py
```

## PCA pilot

The monthly pilot now runs across all 71 months, using up to ten PCA components where the monthly issuer and fund counts allow. Mean five-fold cross-sectional results are:

| Variant | Features | Mean RMSE | Mean MAE | Mean CV R² |
|---|---|---:|---:|---:|
| As filed | Log fund count | 0.02964 | 0.01849 | 0.0065 |
| As filed | Up to ten PCA components | 0.02871 | 0.01701 | 0.0842 |
| Exclude three confirmed bad positions | Log fund count | 0.02964 | 0.01849 | 0.0065 |
| Exclude three confirmed bad positions | Up to ten PCA components | 0.02871 | 0.01701 | 0.0842 |

PCA improves this within-month fit over fund count, and excluding the three confirmed erroneous issuer positions has almost no effect. PCA is estimated on each month’s full holdings matrix before the supervised folds, so this is not a future-month forecast. See [03_pca_embedding_pilot.ipynb](../../notebooks/03_pca_embedding_pilot.ipynb).

## Bond-level PCA comparison

The bond-level comparison uses OSBAP bond-month spread `cs` as the outcome and controls for maturity, duration, log market value, the public investment-grade flag, convexity, and the callable indicator. Five-fold cross-validation keeps all bonds for an issuer in the same fold. Across the 71 months, mean CV R² is 0.4441 for controls alone, 0.3975 after adding up to 64 PCA scores, and 0.4236 for a 64-feature random placebo. PCA does not improve this within-month grouped CV benchmark. PCA is fit on each month’s full issuer holdings matrix before the supervised folds, so this is not future-month prediction.

## Time-based holdouts

Each chronological split fits one PCA basis on training-period holdings and projects test-period issuer holdings into that fixed basis. It compares controls, fund count, ten PCA scores, 64 PCA scores, and a 64-feature random placebo. The longer training period changes the results materially from the earlier two-year pilot:

| Training through | Test months | Model | Test bond-months | RMSE | MAE | OOS R² |
|---|---|---|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | Controls | 31,658 | 0.01257 | 0.00846 | -0.0569 |
| 2024-12 | 2025-01–03 | Controls + fund count | 31,658 | 0.01255 | 0.00844 | -0.0535 |
| 2024-12 | 2025-01–03 | Controls + 10 PCA | 31,658 | 0.01247 | 0.00831 | -0.0393 |
| 2024-12 | 2025-01–03 | Controls + 64 PCA | 31,658 | 0.01180 | 0.00806 | 0.0698 |
| 2024-12 | 2025-01–03 | Controls + random 64 | 31,658 | 0.01260 | 0.00849 | -0.0619 |
| 2025-03 | 2025-04–06 | Controls | 32,322 | 0.01313 | 0.00830 | 0.2208 |
| 2025-03 | 2025-04–06 | Controls + fund count | 32,322 | 0.01311 | 0.00827 | 0.2238 |
| 2025-03 | 2025-04–06 | Controls + 10 PCA | 32,322 | 0.01303 | 0.00816 | 0.2330 |
| 2025-03 | 2025-04–06 | Controls + 64 PCA | 32,322 | 0.01220 | 0.00780 | 0.3279 |
| 2025-03 | 2025-04–06 | Controls + random 64 | 32,322 | 0.01316 | 0.00832 | 0.2180 |
| 2025-06 | 2025-07–11 | Controls | 53,636 | 0.01276 | 0.00865 | 0.0375 |
| 2025-06 | 2025-07–11 | Controls + fund count | 53,636 | 0.01273 | 0.00861 | 0.0418 |
| 2025-06 | 2025-07–11 | Controls + 10 PCA | 53,636 | 0.01274 | 0.00856 | 0.0414 |
| 2025-06 | 2025-07–11 | Controls + 64 PCA | 53,636 | 0.01176 | 0.00794 | 0.1833 |
| 2025-06 | 2025-07–11 | Controls + random 64 | 53,636 | 0.01278 | 0.00867 | 0.0350 |

The 64-component model beats the 10-component and random-placebo models in all three windows. Its OOS R² is modest in the first and final windows, and monthly grouped CV does not show improvement. Treat this as a promising but validation-sensitive result, not a settled predictive finding. See [04_pca_with_controls.ipynb](../../notebooks/04_pca_with_controls.ipynb).


## Trained embedding

The [reference paper](https://economics.princeton.edu/working-papers/upgrading-credit-pricing-and-risk-assessment-through-embeddings/) defines the trained embedding as the ridge-weighted linear combination of PCA firm scores that best explains credit spreads. In this project, the 64-component regression already learns those weights; notebook 05 exposes their PCA contribution as one scalar score. The ridge penalty is selected using three-fold cross-validation grouped by issuer on each training window, then applied to the held-out months. This is a chronological predictive adaptation, not the paper’s exact cross-sectional factor specification.

| Training through | Test months | Model | Test bond-months | RMSE | MAE | OOS R² |
|---|---|---|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | Controls | 31,658 | 0.01258 | 0.00846 | -0.0573 |
| 2024-12 | 2025-01–03 | Controls + trained embedding | 31,658 | 0.01180 | 0.00806 | 0.0693 |
| 2024-12 | 2025-01–03 | Controls + random 64 | 31,658 | 0.01261 | 0.00849 | -0.0624 |
| 2025-03 | 2025-04–06 | Controls | 32,322 | 0.01313 | 0.00830 | 0.2206 |
| 2025-03 | 2025-04–06 | Controls + trained embedding | 32,322 | 0.01220 | 0.00780 | 0.3277 |
| 2025-03 | 2025-04–06 | Controls + random 64 | 32,322 | 0.01316 | 0.00832 | 0.2178 |
| 2025-06 | 2025-07–11 | Controls | 53,636 | 0.01277 | 0.00865 | 0.0372 |
| 2025-06 | 2025-07–11 | Controls + trained embedding | 53,636 | 0.01176 | 0.00794 | 0.1831 |
| 2025-06 | 2025-07–11 | Controls + random 64 | 53,636 | 0.01278 | 0.00867 | 0.0348 |

The ridge penalty selected was 10 in all three windows. The trained-embedding predictions are, by construction, exactly the joint controls-plus-64-PCA ridge predictions: the score is the PCA portion of that fitted model. The score therefore gives a compact representation of the model, not a distinct source of predictive improvement over the 64-component regression. Results and code are in [05_trained_embedding.ipynb](../../notebooks/05_trained_embedding.ipynb).

The project now includes adaptations of the spread-change and volatility benchmarks. The paper’s detailed rating categories and distance-to-default control are still unavailable here; the current rating control is a binary investment-grade flag.


## Market-factor spread-change benchmark

This explanatory benchmark conditions on the realized monthly market-wide spread change, built as the lag-market-value-weighted mean of bond spread changes. It adds bond controls, duration and the current binary investment-grade flag interacted with the market factor, then tests whether the trained embedding interaction adds explanatory power. It uses the same chronological windows and 637,571 matched bond pairs. The rating flag is coarse and should be replaced when granular rating groups are available.

| Training through | Test months | Controls OOS R² | + Trained embedding OOS R² | + Random 64 OOS R² |
|---|---|---:|---:|---:|
| 2024-12 | 2025-01–03 | 0.2204 | 0.2269 | 0.2049 |
| 2025-03 | 2025-04–06 | 0.2535 | 0.2561 | 0.2420 |
| 2025-06 | 2025-07–11 | 0.0562 | 0.0580 | 0.0524 |

The trained embedding adds a small increase over controls in all three windows. This is modest and uses the realized market factor, so it is explanatory rather than a forecast. These test-window scores are not directly comparable with the paper’s rating-group R²: this project uses future windows and a much coarser rating control. See [06_market_factor_changes.ipynb](../../notebooks/06_market_factor_changes.ipynb).

## Monthly spread-change benchmark

The next test uses each bond’s monthly change in `cs`, matched by CUSIP across adjacent months. It contains 637,571 consecutive-month pairs from February 2020 through November 2025. Inputs are measured in the prior month and include the prior spread, bond controls, and the trained embedding. PCA and level-spread ridge weights are fit using data through each split cutoff. Training scores are cross-fitted by issuer so each issuer’s level outcomes do not enter the weights used to create its own training features. The change regression uses ridge penalty 10, carried over from the earlier level benchmark and held fixed for all three models.

| Training through | Test months | Bond changes | Controls OOS R² | + Trained embedding OOS R² | + Random 64 OOS R² | Controls → trained RMSE |
|---|---|---:|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | 29,580 | -0.0963 | -0.0794 | -0.1057 | 0.002630 → 0.002610 |
| 2025-03 | 2025-04–06 | 30,706 | -0.0381 | -0.0344 | -0.0430 | 0.003732 → 0.003725 |
| 2025-06 | 2025-07–11 | 50,790 | -0.0484 | -0.0434 | -0.0574 | 0.002669 → 0.002662 |

The embedding makes small improvements over controls in all three windows. OOS R² is negative in every window, so none of these models beats the test-window mean-change benchmark. Treat this as weak evidence for predicting monthly changes, despite the placebo being slightly worse. This is a forecasting adaptation; the paper’s change benchmark explains market comovement using a contemporaneous market factor. See [07_spread_change_forecast.ipynb](../../notebooks/07_spread_change_forecast.ipynb).



## Spread-volatility benchmark

Monthly volatility is the log of a bond’s trailing three-month standard deviation of monthly `cs` changes. The model predicts next-month log volatility, includes current log volatility, and uses the current value-weighted market spread with duration and investment-grade interactions. As above, PCA and trained-embedding weights use only the training window; the current rating flag is binary. The full panel supplies 536,644 bond-month volatility observations from May 2020 through November 2025.

| Training through | Test months | Bond-months | Controls OOS R² | + Trained embedding OOS R² | + Random 64 OOS R² |
|---|---|---:|---:|---:|---:|
| 2024-12 | 2025-01–03 | 26,992 | 0.5582 | 0.5588 | 0.5582 |
| 2025-03 | 2025-04–06 | 27,175 | 0.4634 | 0.4642 | 0.4632 |
| 2025-06 | 2025-07–11 | 46,383 | 0.4915 | 0.4928 | 0.4916 |

The trained embedding improves OOS R² by only 0.0006–0.0013, and the random placebo is nearly identical to controls. This is little evidence of a meaningful incremental effect. The measure is a monthly adaptation of the paper’s quarterly volatility model. See [08_spread_volatility_benchmark.ipynb](../../notebooks/08_spread_volatility_benchmark.ipynb).

## Reproduce the basic match

With `pyarrow` installed in the project environment:

```bash
python scripts/inspect_osbap.py
```

Raw data is excluded from Git and must be obtained from the linked sources.

## Next steps

The trained embedding is implemented and evaluated on the expanded panel. The monthly spread-change and volatility benchmarks show little incremental gain. Next, rerun rating interactions with granular rating groups when available, then check stability across windows and PCA dimensions.
