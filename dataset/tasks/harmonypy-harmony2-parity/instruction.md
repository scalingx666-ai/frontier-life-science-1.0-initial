Harmony's premise is that cells from different donors can be pooled once a soft k-means in a low-dimensional embedding absorbs the donor-specific shifts, and that an independent implementation of the algorithm should land on the same corrected embedding as the reference one. Answer that question for the PBMC 3,500 cells: run the released reimplementation on the shipped embedding and report how closely its output tracks the reference R run.

`/app/data/pbmc_3500_pcs.tsv.gz` is a gzipped TSV with 3,500 rows and 30 columns `PC1` … `PC30`, no index column; row order is the cell order. `/app/data/pbmc_3500_meta.tsv.gz` is a gzipped TSV with 3,500 rows and columns `donor`, `cell`, aligned row-for-row with the embedding. The batch variable is `donor`. The reimplementation is installed in the image (`import harmonypy`); use its default settings apart from the batch variable, so `random_state`, `max_iter_harmony` and the cluster count stay at their defaults.

Write `/app/harmonized.csv`, a CSV with header `cell,PC1,PC2,...,PC30` and 3,500 data rows in the input order, holding the corrected embedding for each cell at full double precision (at least 12 significant digits; do not round to 2–3 decimals).

Write `/app/parity.json` with exactly these keys:

- `n_cells`: integer, number of cells corrected
- `n_pcs`: integer, number of components in the corrected embedding
- `n_clusters`: integer, number of soft clusters the run settled on
- `n_harmony_iterations`: integer, number of Harmony iterations the run executed
- `objective_first`: float, the Harmony objective recorded at the first iteration
- `objective_last`: float, the Harmony objective recorded at the last iteration

Whether the corrected embedding matches the reference R run is decided by per-component Pearson correlation between your `/app/harmonized.csv` columns and the reference, which the grader holds; every one of the 30 components has to clear 0.99, and their mean has to clear 0.995. `n_cells`, `n_pcs`, `n_clusters` and `n_harmony_iterations` are compared as exact integers; `objective_first` and `objective_last` are compared with a relative tolerance of 1e-2.

You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
