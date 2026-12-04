"""Reference solution: run the released GenKI pipeline on the wild-type microglia.

The only thing added on top of the authors' code is I/O: read the shipped
AnnData, knock out TREM2 with the GenKI facade, and write the ranking in the
contract format.
"""
import os
import sys

# Single-threaded BLAS/torch kernels: multi-threaded reductions change the
# summation order from run to run, which shows up as 1e-5 noise in the scores
# and makes the artifact hash unstable.
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import torch  # noqa: E402

torch.set_num_threads(1)
torch.manual_seed(8096)

sys.path.insert(0, "/solution/repo")

from GenKI import GenKI  # noqa: E402

DATA = "/app/data/microglial_wt.h5ad"
OUT = "/app/targets.tsv"
GRN_DIR = "/app/data/grn"


def main():
    # Authors' defaults; the seed is fixed so the permutation calibration is reproducible.
    # The pcNet GRN is precomputed and shipped; rebuilding it inside the
    # sandbox costs far more than the budget allows.
    model = GenKI.from_h5ad(DATA, ["TREM2"], grn_dir=GRN_DIR, rebuild_grn=False)
    ranked = model.run(epochs=100, seed=8096, n_permutations=100)

    with open(OUT, "w") as fh:
        fh.write("rank\tgene\tscore\n")
        for i, (gene, row) in enumerate(ranked.iterrows(), start=1):
            fh.write(f"{i}\t{str(gene).upper()}\t{float(row['dis']):.6g}\n")

    print(f"wrote {len(ranked)} rows to {OUT}")
    print(ranked.head(10).to_string())


if __name__ == "__main__":
    main()
