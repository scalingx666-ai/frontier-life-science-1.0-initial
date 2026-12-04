#!/usr/bin/env python3
"""Verifier for pydeseq2-deseq2-parity: compare against the released R DESeq2 tables."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(os.environ.get("ANSWER_DIR", "/app"))
EXP = Path(os.environ.get("EXPECTED_DIR", "/tests/expected"))
REWARD = Path(os.environ.get("REWARD_PATH", "/logs/verifier/reward.txt"))

RTOL = 1e-2
ATOL = 1e-10

TABLES = [
    ("results_condition.csv", "results_condition_reference.csv",
     ["gene", "baseMean", "log2FoldChange", "lfcSE", "stat", "pvalue", "padj"]),
    ("results_condition_group.csv", "results_condition_group_reference.csv",
     ["gene", "baseMean", "log2FoldChange", "lfcSE", "stat", "pvalue", "padj"]),
    ("shrunk_condition.csv", "shrunk_condition_reference.csv",
     ["gene", "baseMean", "log2FoldChange", "lfcSE", "pvalue", "padj"]),
]


def finish(reward, detail):
    REWARD.parent.mkdir(parents=True, exist_ok=True)
    REWARD.write_text(f"{reward:.1f}\n")
    print(json.dumps({"reward": reward, **detail}))
    sys.exit(0)


def main():
    for produced, _, _ in TABLES:
        if not (OUT / produced).exists():
            finish(0.0, {"error": f"missing {produced}"})
    if not (OUT / "parity.json").exists():
        finish(0.0, {"error": "missing parity.json"})

    for produced, reference, columns in TABLES:
        ref = pd.read_csv(EXP / reference, index_col=0).sort_index()
        ref = ref.reset_index().rename(columns={"index": "gene"})[columns]
        try:
            got = pd.read_csv(OUT / produced)
        except Exception as exc:
            finish(0.0, {"error": f"unreadable {produced}: {type(exc).__name__}"})
        if list(got.columns) != columns:
            finish(0.0, {"error": f"{produced} columns {list(got.columns)}"})
        if len(got) != len(ref):
            finish(0.0, {"error": f"{produced}: {len(got)} rows, expected {len(ref)}"})
        if got["gene"].astype(str).tolist() != ref["gene"].astype(str).tolist():
            finish(0.0, {"error": f"{produced}: gene order differs"})
        for column in columns[1:]:
            expected = ref[column].to_numpy(float)
            actual = got[column].to_numpy(float)
            bad = ~np.isclose(actual, expected, rtol=RTOL, atol=ATOL)
            if bad.any():
                index = int(np.argmax(bad))
                finish(0.0, {
                    "error": f"{produced} {column} off at {ref['gene'].iloc[index]}: "
                             f"{actual[index]:.6g} vs {expected[index]:.6g}"
                })

    reference = pd.read_csv(EXP / "results_condition_reference.csv", index_col=0)
    grouped = pd.read_csv(EXP / "results_condition_group_reference.csv", index_col=0)
    expected_json = {
        "n_genes": int(len(reference)),
        "n_sig_condition": int((reference["padj"] < 0.05).sum()),
        "n_sig_group": int((grouped["padj"] < 0.05).sum()),
        "top_gene_condition": str(reference["padj"].idxmin()),
        "top_gene_group": str(grouped["padj"].idxmin()),
    }
    try:
        got_json = json.loads((OUT / "parity.json").read_text())
    except Exception as exc:
        finish(0.0, {"error": f"unreadable parity.json: {type(exc).__name__}"})
    if set(got_json) != set(expected_json):
        finish(0.0, {"error": f"parity.json keys {sorted(got_json)}"})
    for key, value in expected_json.items():
        if isinstance(value, int):
            if int(got_json[key]) != value:
                finish(0.0, {"error": f"{key} = {got_json[key]}, expected {value}"})
        elif str(got_json[key]) != value:
            finish(0.0, {"error": f"{key} = {got_json[key]}, expected {value}"})

    finish(1.0, {"genes": expected_json["n_genes"],
                 "n_sig_condition": expected_json["n_sig_condition"],
                 "n_sig_group": expected_json["n_sig_group"]})


if __name__ == "__main__":
    main()
