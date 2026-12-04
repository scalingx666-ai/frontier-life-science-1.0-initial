"""Reference solution: call the released harmonypy entry point and save its output.

This file is I/O only. Every part of the correction (clustering, the ridge
penalty, the mixture weights, the convergence test) happens inside
harmonypy.run_harmony, which is the repository vendored under solution/repo/
and installed in the image as harmonypy==2.1.0.
"""
import csv
import gzip
import json
import os
from pathlib import Path

import numpy as np
import harmonypy as hm

DATA_DIR = Path(os.environ.get("DATA_DIR", "/app/data"))
ANSWER_DIR = Path(os.environ.get("ANSWER_DIR", "/app"))


def read_tsv(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader)
        rows = list(reader)
    cols = {}
    for i, name in enumerate(header):
        values = [row[i] for row in rows]
        try:
            cols[name] = np.array(values, dtype=np.float64)
        except ValueError:
            cols[name] = np.array(values)
    return header, cols


def main():
    pcs_header, pcs_cols = read_tsv(DATA_DIR / "pbmc_3500_pcs.tsv.gz")
    meta_header, meta_cols = read_tsv(DATA_DIR / "pbmc_3500_meta.tsv.gz")

    data_mat = np.column_stack([pcs_cols[name] for name in pcs_header])
    ho = hm.run_harmony(data_mat, meta_cols, ["donor"], verbose=False)
    z_corr = np.asarray(ho.Z_corr)

    ANSWER_DIR.mkdir(parents=True, exist_ok=True)
    with open(ANSWER_DIR / "harmonized.csv", "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["cell"] + [f"PC{i + 1}" for i in range(z_corr.shape[1])])
        for row, cell in zip(z_corr, meta_cols["cell"]):
            writer.writerow([cell] + [repr(float(v)) for v in row])

    objective = [float(x) for x in ho.objective_harmony]
    parity = {
        "n_cells": int(z_corr.shape[0]),
        "n_pcs": int(z_corr.shape[1]),
        "n_clusters": int(ho.K),
        "n_harmony_iterations": int(len(objective)),
        "objective_first": objective[0],
        "objective_last": objective[-1],
    }
    (ANSWER_DIR / "parity.json").write_text(json.dumps(parity, indent=2) + "\n")
    print(json.dumps(parity))


if __name__ == "__main__":
    main()
