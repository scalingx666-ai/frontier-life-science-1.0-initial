"""Reference solution: run PyDESeq2 and reproduce the paper's R parity tables."""
import json
import os
from pathlib import Path

import pandas as pd
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats

DATA = Path(os.environ.get("DATA_DIR", "/app/data"))
OUT = Path(os.environ.get("ANSWER_DIR", "/app"))

RESULTS_COLS = ["gene", "baseMean", "log2FoldChange", "lfcSE", "stat", "pvalue", "padj"]
SHRUNK_COLS = ["gene", "baseMean", "log2FoldChange", "lfcSE", "pvalue", "padj"]


def fit(counts, metadata, design):
    dds = DeseqDataSet(counts=counts, metadata=metadata, design=design, refit_cooks=True, quiet=True)
    dds.deseq2()
    stats = DeseqStats(dds, contrast=["condition", "B", "A"], quiet=True)
    stats.summary()
    return dds, stats


def main():
    counts = pd.read_csv(DATA / "counts.csv", index_col=0).T
    metadata = pd.read_csv(DATA / "metadata.csv", index_col=0)
    counts = counts.loc[metadata.index]

    _, single = fit(counts, metadata, "~condition")
    single_df = single.results_df.sort_index()
    single_df.rename_axis("gene").reset_index()[RESULTS_COLS].to_csv(
        OUT / "results_condition.csv", index=False, float_format="%.10g"
    )

    _, grouped = fit(counts, metadata, "~condition + group")
    grouped_df = grouped.results_df.sort_index()
    grouped_df.rename_axis("gene").reset_index()[RESULTS_COLS].to_csv(
        OUT / "results_condition_group.csv", index=False, float_format="%.10g"
    )

    single.lfc_shrink(coeff="condition[T.B]")
    shrunk_df = single.results_df.sort_index()
    shrunk_df.rename_axis("gene").reset_index()[SHRUNK_COLS].to_csv(
        OUT / "shrunk_condition.csv", index=False, float_format="%.10g"
    )

    summary = {
        "n_genes": int(len(single_df)),
        "n_sig_condition": int((single_df["padj"] < 0.05).sum()),
        "n_sig_group": int((grouped_df["padj"] < 0.05).sum()),
        "top_gene_condition": str(single_df["padj"].idxmin()),
        "top_gene_group": str(grouped_df["padj"].idxmin()),
    }
    (OUT / "parity.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
