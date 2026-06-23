# Credit Embeddings

Research pilot on whether institutional corporate-bond holdings add information about credit spreads.

## Current status

The as-of panel now covers 71 months from January 2020 through November 2025. In chronological tests, 64 PCA components outperform ten components and a 64-feature random placebo, while monthly grouped cross-validation is less favorable. The expanded results and validation limits are summarized in the [feasibility report](reports/data_feasibility/us_data_feasibility.md).

## Next steps

1. Implement the paper-style trained embedding: a cross-validated ridge-weighted combination of PCA components.
2. Compare it with the existing PCA, placebo, and control models on the same chronological splits.

## Data

- [SEC Form N-PORT data](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets): fund holdings and filing dates.
- [OSBAP monthly data](https://openbondassetpricing.com/data/): bond CUSIPs, month-end observations, and credit spreads.

Download and extract N-PORT quarters into `data/nport/<quarter>_nport/`. Place the OSBAP main panel at `data/osbap_main_data_2026/main_panel_2026.parquet`. Raw data is excluded from Git.

## Run the pilot summary

Install `pyarrow`, `pandas`, and `numpy` in the `cred-vector` environment. Run the data preparation script first:

```bash
python scripts/inspect_osbap.py
```

The script writes aggregate counts to `reports/data_feasibility/osbap_pilot_summary.csv`. See the [feasibility report](reports/data_feasibility/us_data_feasibility.md) for interpretation and limitations.

Then open and run the notebooks in order:

- [`01_ownership_baseline.ipynb`](notebooks/01_ownership_baseline.ipynb): compare the simple ownership baseline with a time-only regression.
- [`02_holdings_matrix_diagnostic.ipynb`](notebooks/02_holdings_matrix_diagnostic.ipynb): inspect monthly fund-by-issuer coverage and sparsity.
- [`03_pca_embedding_pilot.ipynb`](notebooks/03_pca_embedding_pilot.ipynb): compare up to ten PCA components with the fund-count baseline across the available months.
- [`04_pca_with_controls.ipynb`](notebooks/04_pca_with_controls.ipynb): compare bond-level spread models with conventional controls and issuer PCA scores, using issuer-grouped folds.

