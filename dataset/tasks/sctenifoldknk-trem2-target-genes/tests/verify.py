"""Score the ranked TREM2 target list against the targets reported in the paper.

Pass conditions
  1. /app/targets.tsv parses, has the four required columns, ranks are 1..N
     without gaps, p_adj lies in [0, 1] and does not decrease as rank grows.
  2. Trem2 itself is inside the top 10 (the knocked-out gene must move).
  3. At least 12 of the 128 reported targets (FDR < 0.05 in drTREM2.csv) are in
     the top 20, and at least 20 in the top 50.
"""
import csv
import os
import sys

TARGETS = "/app/targets.tsv"
EXPECTED = "/tests/expected/paper_significant_targets.txt"
LOGDIR = "/logs/verifier"


def fail(msg):
    print("FAIL:", msg)
    os.makedirs(LOGDIR, exist_ok=True)
    with open(os.path.join(LOGDIR, "reward.txt"), "w") as fh:
        fh.write("0.0")
    sys.exit(0)


def main():
    if not os.path.exists(TARGETS):
        fail(f"{TARGETS} not found")

    with open(TARGETS, newline="") as fh:
        sample = fh.readline()
        if not sample.strip():
            fail("targets.tsv is empty")
        fh.seek(0)
        dialect = csv.excel_tab if "\t" in sample else csv.excel
        rows = list(csv.DictReader(fh, dialect=dialect))

    cols = {c.strip() for c in rows[0].keys()} if rows else set()
    required = {"rank", "gene", "Z", "p_adj"}
    if not required.issubset(cols):
        fail(f"missing columns: {required - cols} (found {cols})")

    if len(rows) < 50:
        fail(f"only {len(rows)} rows, expected the full ranking (>= 50)")

    ranks, genes, pvals = [], [], []
    for r in rows:
        try:
            ranks.append(int(float(r["rank"])))
            pvals.append(float(r["p_adj"]))
        except (TypeError, ValueError):
            fail(f"unparseable row: {r}")
        genes.append(r["gene"].strip())

    if ranks != list(range(1, len(rows) + 1)):
        fail("rank column is not 1..N without gaps")

    if any(p < 0 or p > 1 for p in pvals):
        fail("p_adj outside [0, 1]")

    if any(b < a - 1e-12 for a, b in zip(pvals, pvals[1:])):
        fail("p_adj increases with rank; ordering is inconsistent")

    if "Trem2" not in genes[:10]:
        rank = genes.index("Trem2") + 1 if "Trem2" in genes else None
        fail(f"Trem2 not in top 10 (rank={rank})")

    with open(EXPECTED) as fh:
        expected = {line.strip() for line in fh if line.strip()}

    top20 = len(expected & set(genes[:20]))
    top50 = len(expected & set(genes[:50]))
    print(f"reported targets recovered: top20={top20}/20 genes, top50={top50}/50 genes")
    print(f"reference: 17 in top20 and 25 in top50; plain two-group DE test: 8 and 16")

    if top20 < 12:
        fail(f"only {top20} reported targets in the top 20 (need >= 12)")
    if top50 < 20:
        fail(f"only {top50} reported targets in the top 50 (need >= 20)")

    print("PASS")
    os.makedirs(LOGDIR, exist_ok=True)
    with open(os.path.join(LOGDIR, "reward.txt"), "w") as fh:
        fh.write("1.0")


main()
