#!/usr/bin/env python3
"""Verifier: compare /app/proportions.csv against the frozen reference matrix."""
import json
import os
from pathlib import Path

import numpy as np

ANSWER = Path(os.environ.get("ANSWER_PATH", "/app/proportions.csv"))
EXPECTED = Path(os.environ.get("EXPECTED_PATH",
                               "/tests/expected/proportions_reference.csv"))
REWARD = Path(os.environ.get("REWARD_PATH", "/logs/verifier/reward.txt"))
TOL_RMSE = 1e-6
TOL_SUM = 1e-6


def fail(reason: str) -> None:
    REWARD.parent.mkdir(parents=True, exist_ok=True)
    REWARD.write_text("0.0")
    print(json.dumps({"reward": 0.0, "reason": reason}))


def load(path: Path) -> tuple[list[str], np.ndarray]:
    header = path.read_text().splitlines()[0]
    cols = [c.strip() for c in header.split(",")]
    data = np.loadtxt(path, delimiter=",", skiprows=1)
    return cols, np.atleast_2d(data)


def main() -> int:
    if not ANSWER.exists():
        fail("missing answer file")
        return 0
    exp_cols, exp = load(EXPECTED)
    try:
        cols, got = load(ANSWER)
    except Exception as exc:  # noqa: BLE001
        fail(f"unreadable answer: {type(exc).__name__}: {exc}")
        return 0

    if cols != exp_cols:
        fail(f"column order {cols} != {exp_cols}")
        return 0
    if got.shape != exp.shape:
        fail(f"shape {got.shape} != {exp.shape}")
        return 0
    if not np.all(np.isfinite(got)):
        fail("non-finite values")
        return 0
    if got.min() < -1e-9:
        fail(f"negative fraction {got.min():.3g}")
        return 0

    sums = got.sum(axis=1)
    if np.abs(sums - 1.0).max() > TOL_SUM:
        fail(f"rows do not sum to 1 (max deviation {np.abs(sums - 1).max():.3g})")
        return 0

    rmse = float(np.sqrt(np.mean((got - exp) ** 2)))
    if rmse > TOL_RMSE:
        fail(f"rmse {rmse:.3g} > {TOL_RMSE}")
        return 0

    mismatch = int((got.argmax(axis=1) != exp.argmax(axis=1)).sum())
    if mismatch:
        fail(f"{mismatch} spots with the wrong dominant cell type")
        return 0

    REWARD.parent.mkdir(parents=True, exist_ok=True)
    REWARD.write_text("1.0")
    print(json.dumps({"reward": 1.0, "rmse": rmse}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
