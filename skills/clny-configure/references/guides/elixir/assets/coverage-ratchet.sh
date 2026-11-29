#!/bin/bash
# Responsibilities (cap 4; if changed, UPDATE THIS BLOCK in the same commit;
# if you find this list out of date, fix it — boyscout):
#   (1) run `mix test --cover` and ratchet `.coverage-floor`
#   (2) capture diagnostic output to `_build/diagnostics/` (override: COVERAGE_DIAG_DIR) on every run
#   (3) prune diagnostic logs > 7 days old at start (single trigger)
#   (4) declare failure class with a 3-line semantic header + grep suggestion

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
FLOOR_FILE="$PROJECT_ROOT/.coverage-floor"

DIAG_DIR="${COVERAGE_DIAG_DIR:-$PROJECT_ROOT/_build/diagnostics}"
mkdir -p "$DIAG_DIR"
# Single prune trigger: prune at start so neither success nor failure runs leak logs.
find "$DIAG_DIR" -name "coverage-ratchet-*.log" -type f -mtime +7 -delete 2>/dev/null || true

extract_stored_coverage() {
  FLOOR=$(cat "$FLOOR_FILE" 2>/dev/null || echo 70)
  echo "${FLOOR%%.*}"
}

get_current_coverage() {
  cd "$PROJECT_ROOT"

  TS=$(date -u +%Y-%m-%dT%H-%M-%SZ)
  SHA=$(git rev-parse --short HEAD 2>/dev/null || echo "nogit")
  DIAG_LOG="$DIAG_DIR/coverage-ratchet-${SHA}-${TS}.log"

  if ! MIX_ENV=test mix test --cover --export-coverage default 2>&1 | tee "$DIAG_LOG" >&2; then
    # 3-line semantic failure header (cap; do NOT grow without justifying in the PR body).
    echo "" >&2
    echo "FAILURE: mix test --cover returned non-zero. Captured to: $DIAG_LOG" >&2
    echo "Grep suggestion: grep '\\(FAILED\\|BrokenPipeError\\|error:\\)' \"$DIAG_LOG\" | head -20" >&2
    echo "Retention: log auto-pruned in 7 days." >&2
    return 1
  fi

  MIX_ENV=test mix test.coverage 2>&1 | awk '/\| Total / && !found { gsub(/%/, "", $2); print $2; found=1 }'
}

main() {
  echo "Running coverage ratchet check..."

  STORED_COVERAGE=$(extract_stored_coverage)
  STORED_COVERAGE="${STORED_COVERAGE:-0}"

  echo "   Stored coverage: ${STORED_COVERAGE}%"
  echo "   Running tests with coverage..."

  CURRENT_COVERAGE=$(get_current_coverage)
  TEST_EXIT_CODE=$?

  [[ $TEST_EXIT_CODE -ne 0 ]] && exit 1
  [[ -z "$CURRENT_COVERAGE" ]] && echo "Failed to extract coverage percentage" && exit 1

  CURRENT_INT=${CURRENT_COVERAGE%%.*}
  echo "   Current coverage: ${CURRENT_COVERAGE}% (ratchet uses floor: ${CURRENT_INT}%)"

  if (( CURRENT_INT < STORED_COVERAGE )); then
    echo ""
    echo "COVERAGE DECREASED!"
    echo "   Previous: ${STORED_COVERAGE}%"
    echo "   Current:  ${CURRENT_COVERAGE}%"
    echo "   Add tests to restore coverage to at least ${STORED_COVERAGE}%."
    exit 1
  fi

  if (( CURRENT_INT > STORED_COVERAGE )); then
    echo ""
    echo "Coverage improved: ${STORED_COVERAGE}% -> ${CURRENT_INT}%"
    echo "   Updating .coverage-floor baseline..."
    echo "$CURRENT_INT" > "$FLOOR_FILE"
    git reset HEAD -- . >/dev/null 2>&1 || true
    git add "$FLOOR_FILE"
    git commit --no-verify -m "chore: update coverage baseline to ${CURRENT_INT}%"
  fi

  echo ""
  echo "Coverage check passed"
}

main "$@"
