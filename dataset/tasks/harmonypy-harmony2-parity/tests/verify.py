"""Grade the corrected embedding against the reference R run.

Checks, in order:
  1. /app/harmonized.csv has header cell,PC1..PC30 and 3,500 rows, the cell
     column matches the metadata order in /app/data, and every value is finite.
  2. Per-component Pearson correlation against the repository's reference
     embedding: every component >= 0.99 and the mean >= 0.995.
  3. /app/parity.json reports the run's own numbers: n_clusters,
     n_harmony_iterations exact, objective_first/objective_last within 1e-2
     relative, n_cells/n_pcs match the file.
Writes {"reward": 0|1, "reason": ...} to REWARD_PATH and prints it.
"""
import csv
import gzip
import json
import os
from pathlib import Path

import numpy as np

ANSWER_DIR = Path(os.environ.get("ANSWER_DIR", "/app"))
DATA_DIR = Path(os.environ.get("DATA_DIR", "/app/data"))
EXPECTED_DIR = Path(os.environ.get("EXPECTED_DIR", "/tests/expected"))
REWARD_PATH = Path(os.environ.get("REWARD_PATH", "/logs/verifier/reward.txt"))

EXPECTED = {
    "n_cells": 3500,
    "n_pcs": 30,
    "n_clusters": 100,
    "n_harmony_iterations": 6,
    "objective_first": 795.3323,
    "objective_last": 644.2006,
}
MIN_PC_CORRELATION = 0.99
MIN_MEAN_CORRELATION = 0.995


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


def fail(msg):
    print(json.dumps({"reward": 0, "reason": msg}))
    REWARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    REWARD_PATH.write_text("0.0\n")
    raise SystemExit(0)


def main():
    path = ANSWER_DIR / "harmonized.csv"
    if not path.exists():
        fail("missing /app/harmonized.csv")
    with open(path, newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = list(reader)

    expected_header = ["cell"] + [f"PC{i + 1}" for i in range(EXPECTED["n_pcs"])]
    if header != expected_header:
        fail(f"header is {header[:4]}..., expected cell,PC1,...,PC{EXPECTED['n_pcs']}")
    if len(rows) != EXPECTED["n_cells"]:
        fail(f"row count {len(rows)}, expected {EXPECTED['n_cells']}")

    _, meta = read_tsv(DATA_DIR / "pbmc_3500_meta.tsv.gz")
    cells = [row[0] for row in rows]
    if cells != list(meta["cell"]):
        fail("cell column does not match the metadata order")

    try:
        mat = np.array([[float(v) for v in row[1:]] for row in rows], dtype=np.float64)
    except ValueError:
        fail("non-numeric value in harmonized.csv")
    if mat.shape != (EXPECTED["n_cells"], EXPECTED["n_pcs"]):
        fail(f"matrix shape {mat.shape}")
    if not np.isfinite(mat).all():
        fail("non-finite coordinate in harmonized.csv")

    _, ref_cols = read_tsv(EXPECTED_DIR / "harmonized_reference.tsv.gz")
    ref_names = [n for n in ref_cols if ref_cols[n].dtype == np.float64]
    ref = np.column_stack([ref_cols[n] for n in ref_names])
    if ref.shape != mat.shape:
        fail(f"reference shape {ref.shape} != answer shape {mat.shape}")

    cors = []
    for i in range(mat.shape[1]):
        a = mat[:, i] - mat[:, i].mean()
        b = ref[:, i] - ref[:, i].mean()
        denom = np.linalg.norm(a) * np.linalg.norm(b)
        cors.append(float(np.dot(a, b) / denom) if denom else 0.0)
    min_cor, mean_cor = min(cors), float(np.mean(cors))
    worst = int(np.argmin(cors)) + 1
    if min_cor < MIN_PC_CORRELATION:
        fail(f"PC{worst} correlation {min_cor:.4f} < {MIN_PC_CORRELATION}")
    if mean_cor < MIN_MEAN_CORRELATION:
        fail(f"mean correlation {mean_cor:.4f} < {MIN_MEAN_CORRELATION}")

    jpath = ANSWER_DIR / "parity.json"
    if not jpath.exists():
        fail("missing /app/parity.json")
    parity = json.loads(jpath.read_text())
    for key in EXPECTED:
        if key not in parity:
            fail(f"parity.json missing key {key}")
    for key in ("n_cells", "n_pcs", "n_clusters", "n_harmony_iterations"):
        if parity[key] != EXPECTED[key]:
            fail(f"{key} = {parity[key]}, expected {EXPECTED[key]}")
    for key in ("objective_first", "objective_last"):
        got, want = float(parity[key]), EXPECTED[key]
        if abs(got - want) > 1e-2 * abs(want):
            fail(f"{key} = {got}, expected {want} within 1%")

    result = {
        "reward": 1,
        "min_pc_correlation": round(min_cor, 6),
        "mean_pc_correlation": round(mean_cor, 6),
        "worst_pc": worst,
        "n_cells": EXPECTED["n_cells"],
        "n_clusters": EXPECTED["n_clusters"],
        "n_harmony_iterations": EXPECTED["n_harmony_iterations"],
    }
    print(json.dumps(result))
    REWARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    REWARD_PATH.write_text(f"{float(result['reward']):.1f}\n")


if __name__ == "__main__":
    main()
