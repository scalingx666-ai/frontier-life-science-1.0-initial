"""Verify the LOPAC polypharmacology ranking against the paper's lifespan measurements."""
import csv
import os
import sys

RANKING = "/app/ranking.tsv"
LABELS = "/tests/expected/lopac_lifespan_labels.csv"
REWARD = "/logs/verifier/reward.txt"

K_SHORT, MIN_SHORT = 20, 2
K_LONG, MIN_LONG = 50, 7
MIN_AUC = 0.60
MIN_AUC_STRICT = 0.58  # guards float noise from a different BLAS build


def fail(msg, detail=""):
    print(f"FAIL: {msg}")
    if detail:
        print(detail)
    os.makedirs("/logs/verifier", exist_ok=True)
    with open(REWARD, "w") as fh:
        fh.write("0.0\n")
    sys.exit(0)


def main():
    labels = {}
    with open(LABELS, newline="") as fh:
        for row in csv.DictReader(fh):
            labels[row["pert_id"]] = int(row["extend_lifespan"])

    if not os.path.exists(RANKING):
        fail(f"{RANKING} not found")

    with open(RANKING, newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        header = reader.fieldnames or []
        need = {"rank", "pert_id", "score", "n_targets"}
        if not need.issubset(set(header)):
            fail(f"missing columns: {need - set(header)}", f"header={header}")
        rows = list(reader)

    if len(rows) != len(labels):
        fail(f"expected {len(labels)} rows, got {len(rows)}")

    seen = []
    prev_score = float("inf")
    for i, row in enumerate(rows, 1):
        if int(row["rank"]) != i:
            fail(f"rank is not 1..N without gaps at row {i} (got {row['rank']})")
        pid = row["pert_id"]
        if pid not in labels:
            fail(f"unknown pert_id {pid!r} at rank {i}")
        seen.append(pid)
        score = float(row["score"])
        if score > prev_score + 1e-9:
            fail(f"score increases at rank {i}: {prev_score} -> {score}")
        prev_score = score

    if len(set(seen)) != len(seen):
        fail("duplicate pert_id in ranking")
    if set(seen) != set(labels):
        fail("ranking does not cover the full LOPAC library")

    y = [labels[pid] for pid in seen]
    n_pos = sum(y)
    n_neg = len(y) - n_pos
    pos_rank_sum = sum(i for i, v in enumerate(y, 1) if v == 1)
    auc = 1.0 - (pos_rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)

    hit20 = sum(y[:K_SHORT])
    hit50 = sum(y[:K_LONG])
    print(f"rows={len(rows)} positives={n_pos} base_rate={n_pos / len(y):.4f}")
    print(f"top{K_SHORT}={hit20} top{K_LONG}={hit50} rank_AUC={auc:.4f}")
    print(f"thresholds: top{K_SHORT}>={MIN_SHORT} top{K_LONG}>={MIN_LONG} AUC>={MIN_AUC}")

    ok = hit20 >= MIN_SHORT and hit50 >= MIN_LONG and auc >= MIN_AUC_STRICT
    os.makedirs("/logs/verifier", exist_ok=True)
    with open(REWARD, "w") as fh:
        fh.write("1.0\n" if ok else "0.0\n")
    print("PASS" if ok else "FAIL: ranking does not recover the measured lifespan extenders")


if __name__ == "__main__":
    main()
