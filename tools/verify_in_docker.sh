#!/bin/bash
# Build a task's environment image, run its reference solution inside it, then run
# the verifier image against the produced artifacts. Mirrors how Harbor mounts
# /app (data + deliverables), /solution and /tests.
set -uo pipefail

TASK_DIR="$(cd "$1" && pwd)"
NAME="$(basename "$TASK_DIR")"
WORK="/tmp/p2h_run/$NAME"
LOG="/tmp/p2h_run/$NAME.log"
IMAGE="p2h/$NAME:env"
TEST_IMAGE="p2h/$NAME:tests"

rm -rf "$WORK"; mkdir -p "$WORK/app/data" "$WORK/logs"
: > "$LOG"

echo "=== [$NAME] build env image" | tee -a "$LOG"
if ! DOCKER_BUILDKIT=0 docker build -q -t "$IMAGE" "$TASK_DIR/environment" >>"$LOG" 2>&1; then
  echo "BUILD_FAILED" | tee -a "$LOG"; exit 10
fi
echo "=== [$NAME] build tests image" | tee -a "$LOG"
if ! DOCKER_BUILDKIT=0 docker build -q -t "$TEST_IMAGE" "$TASK_DIR/tests" >>"$LOG" 2>&1; then
  echo "TESTS_BUILD_FAILED" | tee -a "$LOG"; exit 11
fi

cp -R "$TASK_DIR/environment/data/." "$WORK/app/data/"

echo "=== [$NAME] run solution" | tee -a "$LOG"
docker run --rm --platform linux/arm64 \
  -v "$TASK_DIR/solution:/solution:ro" \
  -v "$WORK/app:/app" \
  "$IMAGE" bash /solution/solve.sh >>"$LOG" 2>&1
SOLVE_RC=$?
echo "solve_rc=$SOLVE_RC" | tee -a "$LOG"
if [ $SOLVE_RC -ne 0 ]; then echo "SOLVE_FAILED" | tee -a "$LOG"; exit 12; fi

echo "=== [$NAME] verify" | tee -a "$LOG"
docker run --rm --platform linux/arm64 \
  -v "$WORK/app:/app" \
  -v "$TASK_DIR/tests:/tests:ro" \
  -v "$WORK/logs:/logs" \
  "$TEST_IMAGE" bash /tests/test.sh >>"$LOG" 2>&1
VERIFY_RC=$?
REWARD=$(cat "$WORK/logs/verifier/reward.txt" 2>/dev/null || echo "NA")
echo "verify_rc=$VERIFY_RC reward=$REWARD" | tee -a "$LOG"
echo "DONE $NAME reward=$REWARD" | tee -a "$LOG"
