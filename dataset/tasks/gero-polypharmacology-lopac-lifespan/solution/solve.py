"""Reference solution: run the authors' chemprop fork on LOPAC and rank by polypharmacology."""
import csv
import subprocess
import sys
from pathlib import Path

import pandas as pd

APP = Path("/app")
WORK = Path("/tmp/gero_solve")
WORK.mkdir(parents=True, exist_ok=True)

compounds = pd.read_csv(APP / "data/lopac_compounds.csv")
# The fork expects the SMILES column the checkpoint was trained with.
inp = WORK / "input.csv"
compounds.rename(columns={"smiles": "smiles_cleaned"})[["smiles_cleaned"]].to_csv(inp, index=False)

preds = WORK / "preds.csv"
cmd = [
    sys.executable, "predict.py",
    "--test_path", str(inp),
    "--preds_path", str(preds),
    "--checkpoint_path", str(APP / "data/model/model.pt"),
    "--features_generator", "rdkit_fast_normalized",
    "--features_space", "selected_chembl",
    "--no_features_scaling",
]
subprocess.run(cmd, cwd="/opt/gero_code", check=True)

pred = pd.read_csv(preds)
probs = pred.drop(columns=["smiles_cleaned"]).to_numpy()
assert len(pred) == len(compounds), (len(pred), len(compounds))

n_targets = (probs > 0.5).sum(axis=1)
total_prob = probs.sum(axis=1)
order = sorted(range(len(compounds)), key=lambda i: (-int(n_targets[i]), -float(total_prob[i])))

with open(APP / "ranking.tsv", "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["rank", "pert_id", "score", "n_targets"])
    for rank, i in enumerate(order, 1):
        score = int(n_targets[i]) * 100.0 + float(total_prob[i])
        w.writerow([rank, compounds.pert_id.iloc[i], f"{score:.6f}", int(n_targets[i])])
print("wrote", APP / "ranking.tsv", "rows:", len(order))
