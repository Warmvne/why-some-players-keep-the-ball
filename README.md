# Analytics_Cup_2_0

## Results so far

- Level of evidence of the four body factors: `notebooks/09_consolidation_pistes.ipynb`, section 11; new angles in `notebooks/10_new_angles.ipynb`.
- Every pose signal against every outcome (35 signals x 3 outcomes, one Benjamini-Hochberg family): [appendix M4e](docs/annexe_m4e.md).
- The analysis code: `src/analytics_cup/analysis.py`.

Reproduce from the repository root:

```sh
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking
uv run --frozen python scripts/run_extraction.py
uv run --frozen python scripts/m4e_signal_table.py
```

Data and extraction stay in folders ignored by Git.
