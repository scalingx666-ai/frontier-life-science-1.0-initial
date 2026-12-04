#!/usr/bin/env python3
"""I/O adapter over the released NLSDeconv SLS estimator.

The released repository (solution/repo/deconv.py, class Deconv, method SLS)
performs the soft-threshold least-squares solve, the non-negativity clamp and
the row renormalisation. This script only assembles the shipped matrices into
AnnData objects, calls that released estimator and writes the proportions table.
No deconvolution model is reimplemented here.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from anndata import AnnData

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent / "repo"))
sys.path.insert(0, str(REPO))

from deconv import Deconv  # noqa: E402

DATA = Path(os.environ.get("DATA_DIR", "/app/data")) / "deconv_input.npz"
OUT = Path(os.environ.get("ANSWER_PATH", "/app/proportions.csv"))

# Type order used by the repository's own example (main_example.py).
FLIST = ["astrocytes", "Olig", "endo_mural", "iNeuron", "eNeuron", "microglia"]


def main() -> None:
    d = np.load(DATA, allow_pickle=False)
    st, sc, y = d["st"], d["sc"], d["y"]

    ad_sc = AnnData(X=sc.astype("float64"), obs=pd.DataFrame({"celltype": y.tolist()}))
    ad_st = AnnData(X=st.astype("float64"))

    res, _time, head = Deconv(ad_sc, ad_st, flist=FLIST).SLS()
    res = res.cpu().numpy()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(res, columns=head).to_csv(OUT, index=False, float_format="%.10g")


if __name__ == "__main__":
    main()
