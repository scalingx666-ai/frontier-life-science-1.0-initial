#!/bin/bash
# Reproducibility check: run a task's reference solution twice in the same image,
# compare the hashes of the declared artifacts, then grade the first run.
#
#   bash tools/check_reproducibility.sh dataset/tasks/<task> [more tasks...]
#   bash tools/check_reproducibility.sh dataset/tasks/*        # all tasks
#
# Results: /tmp/p2h_repro/<task>/{run1,run2}/ and /tmp/p2h_repro/summary.tsv
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_ROOT="/tmp/p2h_repro"
mkdir -p "$OUT_ROOT"
SUMMARY="$OUT_ROOT/summary.tsv"
[ -f "$SUMMARY" ] || printf "task\tsolve_r1\tsolve_r2\thashes\n" > "$SUMMARY"

artifacts_of() {  # read task.toml artifacts list with python
  python3 - "$1" <<'PY'
import re, sys, pathlib
t = pathlib.Path(sys.argv[1], "task.toml").read_text()
m = re.search(r"^artifacts\s*=\s*\[(.*?)\]", t, re.S | re.M)
print("\n".join(re.findall(r'"([^"]+)"', m.group(1))) if m else "")
PY
}

hash_artifacts() {  # $1 = work dir, remaining = artifact paths
  local work="$1"; shift
  for a in "$@"; do
    local rel="${a#/app/}"
    if [ -f "$work/app/$rel" ]; then
      printf "%s  %s\n" "$(shasum -a 256 "$work/app/$rel" | cut -d' ' -f1)" "$rel"
    else
      printf "%s  %s\n" "MISSING" "$rel"
    fi
  done
}

for TASK_DIR in "$@"; do
  TASK_DIR="$(cd "$TASK_DIR" && pwd)"
  TASK="$(basename "$TASK_DIR")"
  IMAGE="p2h/$TASK:env"
  TEST_IMAGE="p2h/$TASK:tests"
  WORK="$OUT_ROOT/$TASK"
  echo "=== [$TASK] build"
  DOCKER_BUILDKIT=0 docker build -q -t "$IMAGE" "$TASK_DIR/environment" >/dev/null 2>&1 || { echo "[$TASK] BUILD_FAILED"; continue; }
  DOCKER_BUILDKIT=0 docker build -q -t "$TEST_IMAGE" "$TASK_DIR/tests" >/dev/null 2>&1 || { echo "[$TASK] TESTS_BUILD_FAILED"; continue; }

  ART=()
  while IFS= read -r line; do [ -n "$line" ] && ART+=("$line"); done < <(artifacts_of "$TASK_DIR")

  rcs=()
  for n in 1 2; do
    d="$WORK/run$n"; rm -rf "$d"; mkdir -p "$d/app/data" "$d/logs"
    cp -R "$TASK_DIR/environment/data/." "$d/app/data/"
    docker run --rm --platform linux/arm64 \
      -v "$TASK_DIR/solution:/solution:ro" -v "$d/app:/app" \
      "$IMAGE" bash /solution/solve.sh > "$d/solve.log" 2>&1
    rcs+=("$?")
    hash_artifacts "$d" "${ART[@]}" > "$d/hashes.txt"
  done

  if diff -q "$WORK/run1/hashes.txt" "$WORK/run2/hashes.txt" >/dev/null 2>&1; then H="identical"; else H="DIFFER"; fi

  docker run --rm --platform linux/arm64 \
    -v "$WORK/run1/app:/app" -v "$TASK_DIR/tests:/tests:ro" -v "$WORK/run1/logs:/logs" \
    "$TEST_IMAGE" bash /tests/test.sh > "$WORK/run1/verify.log" 2>&1
  REWARD="$(cat "$WORK/run1/logs/verifier/reward.txt" 2>/dev/null || echo NA)"

  printf "%s\trc=%s\trc=%s\t%s\treward=%s\n" "$TASK" "${rcs[0]}" "${rcs[1]}" "$H" "$REWARD"
  printf "%s\t%s\t%s\t%s\n" "$TASK" "${rcs[0]}" "${rcs[1]}" "$H" >> "$SUMMARY"
done
