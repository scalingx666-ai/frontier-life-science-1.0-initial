"""Score the ranked TREM2 perturbation list against the targets reported for TREM2 loss.

Pass conditions
  1. /app/targets.tsv parses, has rank/gene/score, ranks are 1..N without gaps,
     scores are non-negative and non-increasing.
  2. At least 30 genes are reported and TREM2 sits in the top 5.
  3. At least 8 of the 128 reported TREM2-responsive targets are in the top 20,
     and at least 12 in the top 50.
"""
import csv
import os
import sys

TARGETS = "/app/targets.tsv"
EXPECTED = "/tests/expected/trem2_targets.txt"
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
    required = {"rank", "gene", "score"}
    if not required.issubset(cols):
        fail(f"missing columns: {required - cols} (found {cols})")

    if len(rows) < 30:
        fail(f"only {len(rows)} rows, expected at least 30 significant genes")

    ranks, genes, scores = [], [], []
    for r in rows:
        try:
            ranks.append(int(float(r["rank"])))
            scores.append(float(r["score"]))
        except (TypeError, ValueError):
            fail(f"unparseable row: {r}")
        genes.append(r["gene"].strip().upper())

    if ranks != list(range(1, len(rows) + 1)):
        fail("rank column is not 1..N without gaps")

    if any(s < 0 for s in scores):
        fail("negative score found")

    if any(b > a + 1e-9 for a, b in zip(scores, scores[1:])):
        fail("score increases with rank; ordering is inconsistent")

    if "TREM2" not in genes[:5]:
        rank = genes.index("TREM2") + 1 if "TREM2" in genes else None
        fail(f"TREM2 not in top 5 (rank={rank})")

    with open(EXPECTED) as fh:
        expected = {line.strip().upper() for line in fh if line.strip()}

    top20 = len(expected & set(genes[:20]))
    top50 = len(expected & set(genes[:50]))
    print(f"reported targets recovered: top20={top20}, top50={top50}")
    print("reference: 10 in top20, 14 in top50")

    if top20 < 8:
        fail(f"only {top20} reported targets in the top 20 (need >= 8)")
    if top50 < 12:
        fail(f"only {top50} reported targets in the top 50 (need >= 12)")

    print("PASS")
    os.makedirs(LOGDIR, exist_ok=True)
    with open(os.path.join(LOGDIR, "reward.txt"), "w") as fh:
        fh.write("1.0")


if __name__ == "__main__":
    main()
